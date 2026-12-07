"""Safe full-sync pipeline shared by the durable worker.

The pipeline fetches and validates ERP data before opening its publishing
transaction. PostgreSQL keeps the old canonical rows visible until the new raw
and canonical rows commit together.
"""
import json

from sqlalchemy import text

from app.agents.mapping_agent import resolve_field
from app.connectors.odoo_connector import OdooConnector
from app.db.database import engine
from app.services.data_versions import publish_version_in_transaction


PRODUCT_FIELD_MAP = {
    "name": "prod_nm", "default_code": "sku_cd", "list_price": "unit_cost_hist",
    "qty_available": "stk_qty", "categ_id": "cat_ref",
}
CUSTOMER_FIELD_MAP = {"name": "cust_full_nm", "email": "eml_addr", "phone": "tel_no", "city": "city_nm"}
VENDOR_FIELD_MAP = {"name": "vendor_nm", "email": "contact_eml", "phone": "contact_tel", "city": "city_nm"}


def _flatten(value):
    if isinstance(value, list) and len(value) == 2:
        return value[1]
    return value


def _to_raw(record, field_map):
    return {field_map.get(key, key): _flatten(value) for key, value in record.items()}


def _validate_source(products, customers, vendors, orders):
    if not products:
        raise ValueError("ERP returned no products; canonical data was not changed.")
    ids = set()
    for product in products:
        if not product.get("id") or not product.get("name") or not product.get("default_code"):
            raise ValueError("A product is missing id, name, or SKU.")
        if product["id"] in ids:
            raise ValueError(f"ERP returned duplicate product ID {product['id']}.")
        ids.add(product["id"])
    for order in orders:
        if not order.get("id") or not order.get("date_order"):
            raise ValueError("A sale order is missing id or transaction date.")


def _field_mapping(entity, raw_records):
    samples = {}
    for record in raw_records:
        for field, value in record.items():
            if field != "id":
                samples.setdefault(field, []).append(value)
    mapping = {}
    for field, values in samples.items():
        canonical, confidence, method = resolve_field(entity, field, values)
        if not canonical:
            raise ValueError(f"Unable to map required {entity} field '{field}'.")
        mapping[field] = (canonical, confidence, method)
    return mapping


def _canonical_record(raw_record, mapping):
    return {mapping[key][0]: value for key, value in raw_record.items() if key in mapping}


def _transaction_rows(orders):
    rows = []
    transaction_id = 1
    for order in sorted(orders, key=lambda item: item["id"]):
        if order.get("state") != "sale":
            continue
        partner_id = order["partner_id"][0] if isinstance(order.get("partner_id"), list) else order.get("partner_id")
        for line in order.get("lines", []):
            product_id = line["product_id"][0] if isinstance(line.get("product_id"), list) else line.get("product_id")
            quantity = line.get("product_uom_qty") or 0
            unit_price = line.get("price_unit") or 0
            rows.append({
                "transaction_id": transaction_id, "product_id": product_id, "customer_id": partner_id,
                "quantity": quantity, "unit_price": unit_price, "total_amount": quantity * unit_price,
                "transaction_date": str(order["date_order"]).split(" ")[0],
            })
            transaction_id += 1
    return rows


def _raw_sale_order_rows(orders):
    rows = []
    for order in orders:
        partner_id = order["partner_id"][0] if isinstance(order.get("partner_id"), list) else order.get("partner_id")
        for line in order.get("lines", []):
            product_id = line["product_id"][0] if isinstance(line.get("product_id"), list) else line.get("product_id")
            rows.append({
                "odoo_id": order["id"],
                "raw": json.dumps({
                    "order_id": order["id"], "order_name": order.get("name"), "partner_id": partner_id,
                    "date_order": order.get("date_order"), "product_id": product_id,
                    "product_uom_qty": line.get("product_uom_qty"), "price_unit": line.get("price_unit"),
                    "state": order.get("state"),
                }),
            })
    return rows


def run_full_sync(version_id: int):
    """Fetch, validate, map, and atomically publish a complete Odoo snapshot."""
    odoo = OdooConnector()
    products = odoo.fetch_products()
    customers = odoo.fetch_customers()
    vendors = odoo.fetch_vendors()
    orders = odoo.fetch_sale_orders()
    _validate_source(products, customers, vendors, orders)

    raw_products = [_to_raw(record, PRODUCT_FIELD_MAP) for record in products]
    raw_customers = [_to_raw(record, CUSTOMER_FIELD_MAP) for record in customers]
    raw_vendors = [_to_raw(record, VENDOR_FIELD_MAP) for record in vendors]
    product_mapping = _field_mapping("product", raw_products)
    customer_mapping = _field_mapping("customer", raw_customers)
    vendor_mapping = _field_mapping("vendor", raw_vendors)
    transactions = _transaction_rows(orders)
    raw_sale_orders = _raw_sale_order_rows(orders)

    canonical_products = [_canonical_record(record, product_mapping) for record in raw_products]
    canonical_customers = [_canonical_record(record, customer_mapping) for record in raw_customers]
    for product, source in zip(canonical_products, products):
        product["product_id"] = source["id"]
    for customer, source in zip(canonical_customers, customers):
        customer["customer_id"] = source["id"]

    with engine.begin() as conn:
        # DELETE, rather than TRUNCATE, lets existing readers keep seeing the
        # previous committed snapshot until this complete transaction commits.
        for table in ("raw_products", "raw_customers", "raw_vendors", "raw_sale_orders",
                      "canonical_products", "canonical_customers", "canonical_transactions"):
            conn.execute(text(f"DELETE FROM {table}"))

        conn.execute(text("INSERT INTO raw_products (odoo_id, raw_json) VALUES (:id, CAST(:raw AS jsonb))"), [
            {"id": source["id"], "raw": json.dumps(raw)} for source, raw in zip(products, raw_products)
        ])
        conn.execute(text("INSERT INTO raw_customers (odoo_id, raw_json) VALUES (:id, CAST(:raw AS jsonb))"), [
            {"id": source["id"], "raw": json.dumps(raw)} for source, raw in zip(customers, raw_customers)
        ])
        conn.execute(text("INSERT INTO raw_vendors (odoo_id, raw_json) VALUES (:id, CAST(:raw AS jsonb))"), [
            {"id": source["id"], "raw": json.dumps(raw)} for source, raw in zip(vendors, raw_vendors)
        ])
        if raw_sale_orders:
            conn.execute(text("INSERT INTO raw_sale_orders (odoo_id, raw_json) VALUES (:odoo_id, CAST(:raw AS jsonb))"), raw_sale_orders)
        conn.execute(text("""
            INSERT INTO canonical_products (product_id, product_name, sku, category, unit_price, stock_on_hand)
            VALUES (:product_id, :product_name, :sku, :category, :unit_price, :stock_on_hand)
        """), canonical_products)
        conn.execute(text("""
            INSERT INTO canonical_customers (customer_id, customer_name, email, phone, city)
            VALUES (:customer_id, :customer_name, :email, :phone, :city)
        """), canonical_customers)
        if transactions:
            conn.execute(text("""
                INSERT INTO canonical_transactions
                (transaction_id, product_id, customer_id, quantity, unit_price, total_amount, transaction_date)
                VALUES (:transaction_id, :product_id, :customer_id, :quantity, :unit_price, :total_amount, :transaction_date)
            """), transactions)

        for entity, mapping in (("product", product_mapping), ("customer", customer_mapping), ("vendor", vendor_mapping)):
            conn.execute(text("""
                INSERT INTO field_mappings (entity, source_field, canonical_field, confidence, method)
                VALUES (:entity, :source_field, :canonical_field, :confidence, :method)
            """), [
                {"entity": entity, "source_field": field, "canonical_field": details[0],
                 "confidence": details[1], "method": details[2]}
                for field, details in mapping.items()
            ])

        summary = {
            "products": len(products), "customers": len(customers), "vendors": len(vendors),
            "transactions": len(transactions),
            "total_records": len(products) + len(customers) + len(vendors) + len(transactions),
        }
        for entity, count in (("products", len(products)), ("customers", len(customers)),
                              ("vendors", len(vendors)), ("sale_orders", len(transactions))):
            conn.execute(text("""
                INSERT INTO sync_log (entity, row_count, status)
                VALUES (:entity, :count, 'success')
            """), {"entity": entity, "count": count})
        publish_version_in_transaction(conn, version_id, summary)

    return summary
