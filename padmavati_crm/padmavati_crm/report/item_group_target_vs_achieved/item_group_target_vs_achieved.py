import frappe
from frappe.utils import getdate, get_first_day, get_last_day, add_to_date, date_diff
from datetime import timedelta, datetime


def get_quarter_dates(date):
    """Returns the start and end dates of the quarter for the given date"""
    year = date.year
    month = date.month

    if month in [1, 2, 3]:
        quarter_start = f"{year}-01-01"
        quarter_end = f"{year}-03-31"
    elif month in [4, 5, 6]:
        quarter_start = f"{year}-04-01"
        quarter_end = f"{year}-06-30"
    elif month in [7, 8, 9]:
        quarter_start = f"{year}-07-01"
        quarter_end = f"{year}-09-30"
    else:
        quarter_start = f"{year}-10-01"
        quarter_end = f"{year}-12-31"

    return quarter_start, quarter_end


def execute(filters=None):
    today = getdate()
    today_date = datetime.today().strftime("%Y-%m-%d")
    today_str = today.strftime("%Y-%m-%d")
    first_day_of_month = get_first_day(today)
    last_day_of_month = get_last_day(today)
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)
    quarter_start, quarter_end = get_quarter_dates(today)
    year_start = f"{today.year}-01-01"
    from_date = filters.get("from_date")
    to_date = filters.get("to_date")
    brand = filters.get("brand")
    location_type = filters.get("location_type")
    item_group = filters.get("item_group")

    year_end = f"{today.year}-12-31"
    total_qty = 0

    date_filter = filters.get("date") if filters else "Daily"
    selected_sales_person = filters.get("sales_person") if filters else None

    total_lead_target = 0
    total_target_archieved = 0

    sales_persons = frappe.get_list(
        "Sales Person", filters={"enabled": 1}, fields=["name", "is_group"]
    )
    sales_person_data = {person["name"]: person["is_group"] for person in sales_persons}

    if date_filter == "This Week":
        columns = [
            {
                "label": "Sales Person Name",
                "fieldname": "sales_person_name",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Week Start Date",
                "fieldname": "week_start",
                "fieldtype": "Date",
                "width": 150,
            },
            {
                "label": "Week End Date",
                "fieldname": "week_end",
                "fieldtype": "Date",
                "width": 150,
            },
            {
                "label": "Item Group",
                "fieldname": "item_group",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Brand",
                "fieldname": "brand",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "UOM",
                "fieldname": "uom",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Item Group Target",
                "fieldname": "target",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Item Group Target Achieved",
                "fieldname": "target_achieved",
                "fieldtype": "Data",
                "width": 150,
            },
        ]

        if selected_sales_person:
            if sales_person_data.get(selected_sales_person):
                sales_person_names = [
                    selected_sales_person
                ] + get_all_child_sales_persons(selected_sales_person)
            else:

                sales_person_names = [selected_sales_person]
        else:

            sales_person_names = list(sales_person_data.keys())

        sales_orders = frappe.get_all(
            "Sales Order",
            filters={
                "creation": ["between", [year_start, year_end]],
            },
            fields=["name", "owner", "creation"],
        )

        data = []

        # print("sales_person_names", sales_person_names)

        for sales_person_name in sales_person_names:

            person_data_filters = {
                   "week_start": ["<=", today_str],
                    "week_end": [">=", today_str],
                    "parent": ["in", sales_person_name], 
                }

            if item_group:
                    person_data_filters["item_group"] = item_group

            if brand:
                    person_data_filters["brand"] = brand

            person_data = frappe.get_all(
                "Weekly Item Target Table",
                filters= person_data_filters,
                fields=[
                    "parent as sales_person_name",
                    "week_start",
                    "week_end",
                    "target",
                    "item_group",
                    "brand",
                    "uom",
                ],
            )

           

         


            print("person_data", person_data)

            for person in person_data:
                row = {
                    "sales_person_name": person["sales_person_name"],
                    "target": person["target"],
                    "target_achieved": 0,
                    "date": today_str,
                    "item_group": person["item_group"],
                    "week_start": person["week_start"],
                    "week_end": person["week_end"],
                    "brand": person["brand"],
                    "uom": person["uom"],
                }

                has_sales_order = False

                for order in sales_orders:
                    sales_team_entries = frappe.get_all(
                        "Sales Team",
                        filters={"parent": order["name"]},
                        fields=["sales_person"],
                    )

                    for sales_team_entry in sales_team_entries:
                        if sales_team_entry["sales_person"] == sales_person_name:
                            has_sales_order = True

                            sales_order_items = frappe.get_all(
                                "Sales Order Item",
                                filters={"parent": order["name"]},
                                fields=[
                                    "qty",
                                    "uom",
                                    "brand",
                                    "item_group",
                                    "item_code",
                                    "stock_qty",
                                ],
                            )

                            for item in sales_order_items:
                                if (
                                    item["item_group"] == person["item_group"]
                                    and item["brand"] == person["brand"]
                                ):

                                    if item["uom"] == person["uom"]:
                                        total_qty = item["qty"]
                                    else:
                                        if (
                                            person["uom"] == "Nos"
                                            and item["uom"] == "Box"
                                        ):
                                            total_qty = item[
                                                "stock_qty"
                                            ]  # Use stock_qty from Sales Order Item
                                            # print(
                                            #     f"Using stock_qty: {total_qty} for {item['item_code']}"
                                            # )
                                        else:

                                            # UOMs do not match, convert quantity using UOM conversion table
                                            uom_conversion = frappe.get_all(
                                                "UOM Conversion Detail",
                                                filters={
                                                    "parent": item["item_code"],
                                                    "uom": person["uom"],
                                                },
                                                fields=["conversion_factor"],
                                            )

                                            # print("uom_conversion", uom_conversion)

                                            if uom_conversion:
                                                conversion_factor = uom_conversion[0][
                                                    "conversion_factor"
                                                ]
                                                total_qty = (
                                                    item["qty"] / conversion_factor
                                                )
                                                print(
                                                    f"Converting {item['qty']} {item['uom']} to {total_qty} {person['uom']} using conversion factor {conversion_factor}"
                                                )
                                            else:
                                                print(
                                                    f"No conversion factor found for {item['uom']} to {person['uom']}"
                                                )
                                                total_qty = 0

                                    # Update target_achieved for this salesperson
                                    row["target_achieved"] += total_qty
                                    # print(
                                    #     f"Updated target_achieved: {row['target_achieved']}"
                                    # )

                # If no sales orders were found for the salesperson, target_achieved remains 0
                if not has_sales_order:
                    print(
                        f"No sales orders found for {sales_person_name}. Setting target_achieved to 0."
                    )

                # Ensure target_achieved does not exceed the target
                if row["target_achieved"] > row.get("target", 0):
                    row["target_achieved"] = row["target_achieved"]
                # Append the row for this specific item_group, brand, uom combination
                # if row["target_achieved"] > 0:
                data.append(row)

                # Accumulate the total targets
                total_lead_target += row.get("target", 0)
                total_target_archieved += row.get("target_achieved", 0)

        # Add a total row if there is data
        if data:
            total_row = {
                "sales_person_name": "<b>Total</b>",
                "date": "",
                "item_group": "",
                "brand": "",
                "uom": "",
                "target": f"{total_lead_target}",
                "target_achieved": f"{total_target_archieved}",
            }
            data.append(total_row)

        # for row in data:
        #     row["target_achieved"] = frappe.db.count(
        #         "Lead",
        #         {
        #             "custom_sales_person": row["sales_person_name"],
        #             "creation": [
        #                 "between",
        #                 [row["week_start"], row["week_end"]],
        #             ],
        #         },
        #     )

        #     total_lead_target += row.get("target", 0)
        #     total_target_archieved += row.get("target_achieved", 0)

        # if len(data) > 1:
        #     total_row = {
        #         "sales_person_name": "<b>Total Item Group Target</b>",
        #         "quarter_start_date": "",
        #         "quarter_end_date": "",
        #         "target": f"{total_lead_target}",
        #         "target_achieved": f"{total_target_archieved}",
        #     }

        #     # Append the total row to the data
        #     data.append(total_row)

    elif date_filter == "This Month":
        columns = [
            {
                "label": "Sales Person Name",
                "fieldname": "sales_person_name",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Month Start Date",
                "fieldname": "month_start_date",
                "fieldtype": "Date",
                "width": 150,
            },
            {
                "label": "Month End Date",
                "fieldname": "month_end_date",
                "fieldtype": "Date",
                "width": 150,
            },
            {
                "label": "Item Group",
                "fieldname": "item_group",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Brand",
                "fieldname": "brand",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "UOM",
                "fieldname": "uom",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Item Group Target",
                "fieldname": "target",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Item Group Target Achieved",
                "fieldname": "target_achieved",
                "fieldtype": "Data",
                "width": 150,
            },
        ]

        if selected_sales_person:
            if sales_person_data.get(selected_sales_person):
                sales_person_names = [
                    selected_sales_person
                ] + get_all_child_sales_persons(selected_sales_person)
            else:

                sales_person_names = [selected_sales_person]
        else:

            sales_person_names = list(sales_person_data.keys())

        # print("last_day_of_month", last_day_of_month)
        # print("first_day_of_month", first_day_of_month)

        # data = frappe.get_all(
        #     "Monthly Item Target Table",
        #     filters={
        #         "month_start_date": ["=", first_day_of_month],
        #         "month_end_date": ["=", last_day_of_month],
        #         "parent": ["in", sales_person_names],
        #     },
        #     fields=[
        #         "parent as sales_person_name",
        #         "month_start_date",
        #         "month_end_date",
        #         "target",
        #         "item_group",
        #         "brand",
        #         "uom",
        #     ],
        # )

        sales_orders = frappe.get_all(
            "Sales Order",
            filters={
                "creation": ["between", [year_start, year_end]],
            },
            fields=["name", "owner", "creation"],
        )

        # print("Sales Orders:", sales_orders)

        data = []

        for sales_person_name in sales_person_names:

            person_data_filters = {
                   "month_start_date": ["=", first_day_of_month],
                    "month_end_date": ["=", last_day_of_month],
                    "parent": ["in", sales_person_name],
                }

            if item_group:
                    person_data_filters["item_group"] = item_group

            if brand:
                    person_data_filters["brand"] = brand

            person_data = frappe.get_all(
                "Monthly Item Target Table",
                filters=person_data_filters,
                fields=[
                    "parent as sales_person_name",
                    "month_start_date",
                    "month_end_date",
                    "target",
                    "item_group",
                    "brand",
                    "uom",
                ],
            )

            for person in person_data:
                row = {
                    "sales_person_name": person["sales_person_name"],
                    "target": person["target"],
                    "target_achieved": 0,
                    "date": today_str,
                    "item_group": person["item_group"],
                    "month_start_date": person["month_start_date"],
                    "month_end_date": person["month_end_date"],
                    "brand": person["brand"],
                    "uom": person["uom"],
                }

                # Flag to track if any sales orders are matched
                has_sales_order = False

                # Loop through all sales orders to calculate target achieved
                for order in sales_orders:
                    sales_team_entries = frappe.get_all(
                        "Sales Team",
                        filters={"parent": order["name"]},
                        fields=["sales_person"],
                    )

                    for sales_team_entry in sales_team_entries:
                        if sales_team_entry["sales_person"] == sales_person_name:
                            has_sales_order = (
                                True  # Mark that this salesperson has sales orders
                            )

                            # Fetch all items in the sales order that match the salesperson
                            sales_order_items = frappe.get_all(
                                "Sales Order Item",
                                filters={"parent": order["name"]},
                                fields=[
                                    "qty",
                                    "uom",
                                    "brand",
                                    "item_group",
                                    "item_code",
                                    "stock_qty",
                                ],
                            )

                            for item in sales_order_items:
                                if (
                                    item["item_group"] == person["item_group"]
                                    and item["brand"] == person["brand"]
                                ):

                                    # Check UOMs
                                    if item["uom"] == person["uom"]:
                                        # If UOMs match, use the quantity directly
                                        total_qty = item["qty"]
                                    else:
                                        if (
                                            person["uom"] == "Nos"
                                            and item["uom"] == "Box"
                                        ):
                                            # Use stock_qty directly from the Sales Order Item
                                            total_qty = item[
                                                "stock_qty"
                                            ]  # Use stock_qty from Sales Order Item
                                            # print(
                                            #     f"Using stock_qty: {total_qty} for {item['item_code']}"
                                            # )
                                        else:

                                            # UOMs do not match, convert quantity using UOM conversion table
                                            uom_conversion = frappe.get_all(
                                                "UOM Conversion Detail",
                                                filters={
                                                    "parent": item["item_code"],
                                                    "uom": person["uom"],
                                                },
                                                fields=["conversion_factor"],
                                            )

                                            # print("uom_conversion", uom_conversion)

                                            if uom_conversion:
                                                conversion_factor = uom_conversion[0][
                                                    "conversion_factor"
                                                ]
                                                total_qty = (
                                                    item["qty"] / conversion_factor
                                                )
                                                # print(
                                                #     f"Converting {item['qty']} {item['uom']} to {total_qty} {person['uom']} using conversion factor {conversion_factor}"
                                                # )
                                            else:
                                                # print(
                                                #     f"No conversion factor found for {item['uom']} to {person['uom']}"
                                                # )
                                                total_qty = 0

                                    # Update target_achieved for this salesperson
                                    row["target_achieved"] += total_qty
                                    # print(
                                    #     f"Updated target_achieved: {row['target_achieved']}"
                                    # )

                # If no sales orders were found for the salesperson, target_achieved remains 0
                if not has_sales_order:
                    print(
                        f"No sales orders found for {sales_person_name}. Setting target_achieved to 0."
                    )

                # Ensure target_achieved does not exceed the target
                if row["target_achieved"] > row.get("target", 0):
                    row["target_achieved"] = row["target_achieved"]
                # Append the row for this specific item_group, brand, uom combination
                # if row["target_achieved"] > 0:
                data.append(row)

                # Accumulate the total targets
                total_lead_target += row.get("target", 0)
                total_target_archieved += row.get("target_achieved", 0)

        # Add a total row if there is data
        if data:
            total_row = {
                "sales_person_name": "<b>Total</b>",
                "date": "",
                "item_group": "",
                "brand": "",
                "uom": "",
                "target": f"{total_lead_target}",
                "target_achieved": f"{total_target_archieved}",
            }
            data.append(total_row)

        # for row in data:
        #     row["target_achieved"] = frappe.db.count(
        #         "Lead",
        #         {
        #             "custom_sales_person": row["sales_person_name"],
        #             "creation": [
        #                 "between",
        #                 [row["month_start_date"], row["month_end_date"]],
        #             ],
        #         },
        #     )

        #     total_lead_target += row.get("target", 0)
        #     total_target_archieved += row.get("target_achieved", 0)

        # if len(data) > 1:
        #     total_row = {
        #         "sales_person_name": "<b>Total Item Group Target</b>",
        #         "quarter_start_date": "",
        #         "quarter_end_date": "",
        #         "target": f"{total_lead_target}",
        #         "target_achieved": f"{total_target_archieved}",
        #     }

        #     # Append the total row to the data
        #     data.append(total_row)

    elif date_filter == "This Quarter":
        columns = [
            {
                "label": "Sales Person Name",
                "fieldname": "sales_person_name",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Quarter Start Date",
                "fieldname": "quarter_start_date",
                "fieldtype": "Date",
                "width": 150,
            },
            {
                "label": "Quarter End Date",
                "fieldname": "quarter_end_date",
                "fieldtype": "Date",
                "width": 150,
            },
            {
                "label": "Item Group",
                "fieldname": "item_group",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Brand",
                "fieldname": "brand",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "UOM",
                "fieldname": "uom",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Item Group Target",
                "fieldname": "target",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Item Group Target Achieved",
                "fieldname": "target_achieved",
                "fieldtype": "Data",
                "width": 150,
            },
        ]

        if selected_sales_person:
            if sales_person_data.get(selected_sales_person):
                sales_person_names = [
                    selected_sales_person
                ] + get_all_child_sales_persons(selected_sales_person)
            else:

                sales_person_names = [selected_sales_person]
        else:

            sales_person_names = list(sales_person_data.keys())

        # print("quarter_end", quarter_end)
        # print("quarter_start", quarter_start)

        # data = frappe.get_all(
        #     "Quarterly Item Target Table",
        #     filters={
        #         "quarter_start_date": ["<=", today_str],
        #         "quarter_end_date": [">=", today_str],
        #         "parent": ["in", sales_person_names],
        #     },
        #     fields=[
        #         "parent as sales_person_name",
        #         "quarter_start_date",
        #         "quarter_end_date",
        #         "target",
        #         "item_group",
        #         "brand",
        #         "uom",
        #     ],
        # )

        sales_orders = frappe.get_all(
            "Sales Order",
            filters={
                "creation": ["between", [quarter_start, quarter_end]],
            },
            fields=["name", "owner", "creation"],
        )

        data = []

        for sales_person_name in sales_person_names:

            person_data_filters = {
                    "quarter_start_date": ["<=", today_str],
                    "quarter_end_date": [">=", today_str],
                    "parent": ["in", sales_person_name],
                }

            if item_group:
                    person_data_filters["item_group"] = item_group

            if brand:
                    person_data_filters["brand"] = brand


            person_data = frappe.get_all(
                "Quarterly Item Target Table",
                filters=person_data_filters,
                fields=[
                    "parent as sales_person_name",
                    "quarter_start_date",
                    "quarter_end_date",
                    "target",
                    "item_group",
                    "brand",
                    "uom",
                ],
            )


            for person in person_data:
                row = {
                    "sales_person_name": person["sales_person_name"],
                    "target": person["target"],
                    "target_achieved": 0,
                    "date": today_str,
                    "item_group": person["item_group"],
                    "quarter_start_date": person["quarter_start_date"],
                    "quarter_end_date": person["quarter_end_date"],
                    "brand": person["brand"],
                    "uom": person["uom"],
                }

                # Flag to track if any sales orders are matched
                has_sales_order = False

                # Loop through all sales orders to calculate target achieved
                for order in sales_orders:
                    sales_team_entries = frappe.get_all(
                        "Sales Team",
                        filters={"parent": order["name"]},
                        fields=["sales_person"],
                    )

                    for sales_team_entry in sales_team_entries:
                        if sales_team_entry["sales_person"] == sales_person_name:
                            has_sales_order = (
                                True  # Mark that this salesperson has sales orders
                            )

                            # Fetch all items in the sales order that match the salesperson
                            sales_order_items = frappe.get_all(
                                "Sales Order Item",
                                filters={"parent": order["name"]},
                                fields=[
                                    "qty",
                                    "uom",
                                    "brand",
                                    "item_group",
                                    "item_code",
                                    "stock_qty",
                                ],
                            )

                            for item in sales_order_items:
                                if (
                                    item["item_group"] == person["item_group"]
                                    and item["brand"] == person["brand"]
                                ):

                                    # Check UOMs
                                    if item["uom"] == person["uom"]:
                                        # If UOMs match, use the quantity directly
                                        total_qty = item["qty"]
                                    else:
                                        if (
                                            person["uom"] == "Nos"
                                            and item["uom"] == "Box"
                                        ):
                                            # Use stock_qty directly from the Sales Order Item
                                            total_qty = item[
                                                "stock_qty"
                                            ]  # Use stock_qty from Sales Order Item
                                            # print(
                                            #     f"Using stock_qty: {total_qty} for {item['item_code']}"
                                            # )
                                        else:

                                            # UOMs do not match, convert quantity using UOM conversion table
                                            uom_conversion = frappe.get_all(
                                                "UOM Conversion Detail",
                                                filters={
                                                    "parent": item["item_code"],
                                                    "uom": person["uom"],
                                                },
                                                fields=["conversion_factor"],
                                            )

                                            # print("uom_conversion", uom_conversion)

                                            if uom_conversion:
                                                conversion_factor = uom_conversion[0][
                                                    "conversion_factor"
                                                ]
                                                total_qty = (
                                                    item["qty"] / conversion_factor
                                                )
                                                # print(
                                                #     f"Converting {item['qty']} {item['uom']} to {total_qty} {person['uom']} using conversion factor {conversion_factor}"
                                                # )
                                            else:
                                                # print(
                                                #     f"No conversion factor found for {item['uom']} to {person['uom']}"
                                                # )
                                                total_qty = 0

                                    # Update target_achieved for this salesperson
                                    row["target_achieved"] += total_qty
                                    # print(
                                    #     f"Updated target_achieved: {row['target_achieved']}"
                                    # )

                # If no sales orders were found for the salesperson, target_achieved remains 0
                if not has_sales_order:
                    print(
                        f"No sales orders found for {sales_person_name}. Setting target_achieved to 0."
                    )

                # Ensure target_achieved does not exceed the target
                if row["target_achieved"] > row.get("target", 0):
                    row["target_achieved"] = row["target_achieved"]

                data.append(row)

                # Accumulate the total targets
                total_lead_target += row.get("target", 0)
                total_target_archieved += row.get("target_achieved", 0)

        # Add a total row if there is data
        if data:
            total_row = {
                "sales_person_name": "<b>Total</b>",
                "date": "",
                "item_group": "",
                "brand": "",
                "uom": "",
                "target": f"{total_lead_target}",
                "target_achieved": f"{total_target_archieved}",
            }
            data.append(total_row)

    elif date_filter == "This Year":
        columns = [
            {
                "label": "Sales Person Name",
                "fieldname": "sales_person_name",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Quarter Start Date",
                "fieldname": "quarter_start_date",
                "fieldtype": "Date",
                "width": 150,
            },
            {
                "label": "Quarter End Date",
                "fieldname": "quarter_end_date",
                "fieldtype": "Date",
                "width": 150,
            },
            {
                "label": "Item Group",
                "fieldname": "item_group",
                "fieldtype": "Data",
                "width": 150,
            },
            {"label": "Brand", "fieldname": "brand", "fieldtype": "Data", "width": 150},
            {"label": "UOM", "fieldname": "uom", "fieldtype": "Data", "width": 150},
            {
                "label": "Item Group Target",
                "fieldname": "target",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Item Group Target Achieved",
                "fieldname": "target_achieved",
                "fieldtype": "Data",
                "width": 150,
            },
        ]

        # Determine the sales persons to include
        if selected_sales_person:
            if sales_person_data.get(selected_sales_person):
                sales_person_names = [
                    selected_sales_person
                ] + get_all_child_sales_persons(selected_sales_person)
            else:
                sales_person_names = [selected_sales_person]
        else:
            sales_person_names = list(sales_person_data.keys())

        # Fetch sales orders created in the specified year
        sales_orders = frappe.get_all(
            "Sales Order",
            filters={
                "creation": ["between", [year_start, year_end]],
            },
            fields=["name", "owner", "creation"],
        )

        # print("Sales Orders:", sales_orders)

        data = []
        # total_lead_target = 0
        # total_target_archieved = 0

        print("sales_person_names", sales_person_names)

        # Process each sales person
        for sales_person_name in sales_person_names:

            person_data_filters = {
                    "quarter_start_date": ["<=", year_end],
                    "quarter_end_date": [">=", year_start],
                    "parent": ["in", sales_person_name],
                }

            if item_group:
                    person_data_filters["item_group"] = item_group

            if brand:
                    person_data_filters["brand"] = brand

            person_data = frappe.get_all(
                "Quarterly Item Target Table",
                filters=person_data_filters,
                fields=[
                    "parent as sales_person_name",
                    "quarter_start_date",
                    "quarter_end_date",
                    "target",
                    "item_group",
                    "brand",
                    "uom",
                ],
            )

            for person in person_data:
                row = {
                    "sales_person_name": person["sales_person_name"],
                    "quarter_start_date": person["quarter_start_date"],
                    "quarter_end_date": person["quarter_end_date"],
                    "target": person["target"],
                    "target_achieved": 0,
                    "item_group": person["item_group"],
                    "brand": person["brand"],
                    "uom": person["uom"],
                }

                has_sales_order = False

                # Calculate target achieved from sales orders
                for order in sales_orders:
                    sales_team_entries = frappe.get_all(
                        "Sales Team",
                        filters={"parent": order["name"]},
                        fields=["sales_person"],
                    )

                    print("sales_team_entries--->", sales_team_entries)

                    for sales_team_entry in sales_team_entries:
                        if sales_team_entry["sales_person"] == sales_person_name:
                            has_sales_order = (
                                True  # Mark that this salesperson has sales orders
                            )

                            print("sales_person_name \n\n\n\n\n\n", sales_person_name)

                            # Fetch all items in the sales order that match the salesperson
                            sales_order_items = frappe.get_all(
                                "Sales Order Item",
                                filters={"parent": order["name"]},
                                fields=[
                                    "qty",
                                    "uom",
                                    "brand",
                                    "item_group",
                                    "item_code",
                                    "stock_qty",
                                ],
                            )

                            print("sales_order_items---->", sales_order_items)

                            for item in sales_order_items:
                                if (
                                    item["item_group"] == person["item_group"]
                                    and item["brand"] == person["brand"]
                                    # and  item["uom"] == person["uom"]
                                ):

                                    # Check UOMs
                                    if item["uom"] == person["uom"]:
                                        # If UOMs match, use the quantity directly
                                        total_qty = item["qty"]
                                    else:
                                        if (
                                            person["uom"] == "Nos"
                                            and item["uom"] == "Box"
                                        ):
                                            # Use stock_qty directly from the Sales Order Item
                                            total_qty = item[
                                                "stock_qty"
                                            ]  # Use stock_qty from Sales Order Item
                                            # print(
                                            #     f"Using stock_qty: {total_qty} for {item['item_code']}"
                                            # )
                                        else:

                                            # UOMs do not match, convert quantity using UOM conversion table
                                            uom_conversion = frappe.get_all(
                                                "UOM Conversion Detail",
                                                filters={
                                                    "parent": item["item_code"],
                                                    "uom": person["uom"],
                                                },
                                                fields=["conversion_factor"],
                                            )

                                            # print("uom_conversion", uom_conversion)

                                            if uom_conversion:
                                                conversion_factor = uom_conversion[0][
                                                    "conversion_factor"
                                                ]
                                                total_qty = (
                                                    item["qty"] / conversion_factor
                                                )
                                                # print(
                                                #     f"Converting {item['qty']} {item['uom']} to {total_qty} {person['uom']} using conversion factor {conversion_factor}"
                                                # )
                                            else:
                                                # print(
                                                #     f"No conversion factor found for {item['uom']} to {person['uom']}"
                                                # )
                                                total_qty = 0

                                    # Update target_achieved for this salesperson
                                    row["target_achieved"] += total_qty
                                    # print(
                                    #     f"Updated target_achieved: {row['target_achieved']}"
                                    # )

                # If no sales orders were found for the salesperson, target_achieved remains 0
                if not has_sales_order:
                    print(
                        f"No sales orders found for {sales_person_name}. Setting target_achieved to 0."
                    )

                # Ensure target_achieved does not exceed the target
                if row["target_achieved"] > row.get("target", 0):
                    row["target_achieved"] = row["target_achieved"]
                # Append the row for this specific item_group, brand, uom combination
                # if row["target_achieved"] > 0:
                data.append(row)

                # Accumulate the total targets
                total_lead_target += row.get("target", 0)
                total_target_archieved += row.get("target_achieved", 0)

        # Add a total row if there is data
        if data:
            total_row = {
                "sales_person_name": "<b>Total</b>",
                "item_group": "",
                "brand": "",
                "uom": "",
                "target": total_lead_target,
                "target_achieved": total_target_archieved,
            }
            data.append(total_row)

    # elif date_filter == "Custom":
    #     if from_date and to_date:

    #         # number_of_days = date_diff(to_date, from_date) + 1  # Including the last day
    #         # Custom date range
    #         start_of_day = f"{from_date} 00:00:00"
    #         end_of_day = f"{to_date} 23:59:59"
    #     else:

    #         from_date = today_date
    #         to_date = today_date
    #         # "Today" case (default behavior)
    #         start_of_day = f"{today_date} 00:00:00"
    #         end_of_day = f"{today_date} 23:59:59"
    #         # number_of_days = 1

    #     # print("start_of_day", start_of_day)
    #     # print("end_of_day", end_of_day)
    #     columns = [
    #         {
    #             "label": "Sales Person Name",
    #             "fieldname": "sales_person_name",
    #             "fieldtype": "Data",
    #             "width": 250,
    #         },
    #         # {
    #         #     "label": "Area Location Type",
    #         #     "fieldname": "location_type",
    #         #     "fieldtype": "Data",
    #         #     "width": 150,
    #         # },
    #         # {
    #         #     "label": "Area Location Name",
    #         #     "fieldname": "location_name",
    #         #     "fieldtype": "Data",
    #         #     "width": 150,
    #         # },
    #         {
    #             "label": "Employee Designation",
    #             "fieldname": "custom_employee_designation",
    #             "fieldtype": "Data",
    #             "width": 250,
    #         },
    #         # {"label": "Date", "fieldname": "date", "fieldtype": "Date", "width": 150},
    #         {
    #             "label": "Item Group",
    #             "fieldname": "item_group",
    #             "fieldtype": "Data",
    #             "width": 150,
    #         },
    #         {
    #             "label": "Brand",
    #             "fieldname": "brand",
    #             "fieldtype": "Data",
    #             "width": 150,
    #         },
    #         {
    #             "label": "UOM",
    #             "fieldname": "uom",
    #             "fieldtype": "Data",
    #             "width": 150,
    #         },
    #         {
    #             "label": "Item Group Target",
    #             "fieldname": "target",
    #             "fieldtype": "Data",
    #             "width": 150,
    #         },
    #         {
    #             "label": "Item Group Achieved",
    #             "fieldname": "target_achieved",
    #             "fieldtype": "Data",
    #             "width": 150,
    #         },
    #     ]

    #     if selected_sales_person:
    #         if sales_person_data.get(selected_sales_person):
    #             sales_person_names = [
    #                 selected_sales_person
    #             ] + get_all_child_sales_persons(selected_sales_person)
    #         else:

    #             sales_person_names = [selected_sales_person]
    #     else:

    #         sales_person_names = list(sales_person_data.keys())

    #     # print("Filtered Sales Person Names:", sales_person_names)

    #     # data = frappe.get_all(
    #     #     "Daily Item Group Target",
    #     #     filters={
    #     #         "parent": ["in", sales_person_names],
    #     #         "date": ["<=", today_str],
    #     #         "to_date": [">=", today_str],
    #     #     },
    #     #     fields=[
    #     #         "parent as sales_person_name",
    #     #         "date",
    #     #         "to_date",
    #     #         "target",
    #     #         "item_group",
    #     #         "brand",
    #     #         "uom",
    #     #     ],
    #     # )

    #     sales_orders = frappe.get_all(
    #         "Sales Order",
    #         filters={
    #             "creation": ["between", [start_of_day, end_of_day]],
    #         },
    #         fields=["name", "owner", "creation"],
    #     )

    #     # print("sales_orders", sales_orders)
    #     # total_lead_target = 0
    #     # total_target_archieved = 0

    #     data = []
    #     if not sales_orders:
    #         print("No sales orders found. Skipping sales person checks.")
    #     else:
    #         for sales_person_name in sales_person_names:
    #             person_data_filters = {
    #                 "parent": sales_person_name,
    #                 "date": ["<=", today_str],
    #                 "to_date": [">=", today_str],
    #             }

    #             if item_group:
    #                 person_data_filters["item_group"] = item_group

    #             if brand:
    #                 person_data_filters["brand"] = brand

    #             # if location_type:
    #             #     person_data_filters["location_type"] = location_type

                    

    #             sales_person_details = frappe.get_all(
    #                 "Sales Person",
    #                 filters={"name": sales_person_name},
    #                 fields=["custom_employee_designation", "employee"],
    #             )


    #             employee_name = sales_person_details[0].get("employee")
                
    #             if employee_name:
    #                 employee_data = frappe.get_value("Employee", {"name": employee_name}, "holiday_list")
                    
    #                 if employee_data:
    #                     print("employee_data:", employee_data)

    #                     holiday_list = frappe.get_doc("Holiday List", employee_data)
    #                     print("holiday_list:", holiday_list.holidays)

    #                     holiday_dates = [holiday_entry.get("holiday_date") for holiday_entry in holiday_list.holidays]
    #             else:
    #                 print(f"Salesperson {sales_person_name} has no associated employee data.")
    #                 employee_data = None 
    #                 holiday_dates = []

    #             # Fetch location details for the salesperson
    #             sales_person_data_filters = {"sales_person_name": sales_person_name}
    #             location_details = frappe.get_all(
    #                 "Sales Person",
    #                 filters=sales_person_data_filters,
    #                 fields=[
    #                     "custom_location_list.location_type",
    #                     "custom_location_list.location_name",
    #                 ],
    #             )

    #             unique_location_types = set()
    #             location_names = []

    #             for location in location_details:
    #                 if location["location_type"] is not None:
    #                     unique_location_types.add(location["location_type"])
    #                     location_names.append(location["location_name"])

    #             location_type = ", ".join(unique_location_types)
    #             location_name = ", ".join(location_names)

    #             # Fetch the Daily Item Group Target data
    #             person_data = frappe.get_all(
    #                 "Daily Item Group Target",
    #                 filters=person_data_filters,
    #                 fields=[
    #                     "parent as sales_person_name",
    #                     "target",
    #                     "item_group",
    #                     "brand",
    #                     "uom",
    #                     "date",
    #                     "to_date",
    #                     "included_sundays",
    #                     "consider_holiday_list"
    #                 ],
    #             )

    #             print("person_data:", person_data)
                

    #             for person in person_data:
    #                 person_date = (
    #                     datetime.strptime(person["date"], "%Y-%m-%d").date()
    #                     if isinstance(person["date"], str)
    #                     else person["date"]
    #                 )
    #                 person_to_date = (
    #                     datetime.strptime(person["to_date"], "%Y-%m-%d").date()
    #                     if isinstance(person["to_date"], str)
    #                     else person["to_date"]
    #                 )
                    

    #                 from_date_obj = datetime.strptime(from_date, "%Y-%m-%d").date()
    #                 to_date_obj = datetime.strptime(to_date, "%Y-%m-%d").date()

    #                 if to_date_obj > person_to_date:
    #                     total_target = 0
    #                 else:
    #                     valid_from_date = max(person_date, from_date_obj)
    #                     valid_to_date = min(person_to_date, to_date_obj)

    #                     # Calculate number of days within the valid range
    #                     number_of_days = (valid_to_date - valid_from_date).days + 1

    #                     # Check if included_sundays is not ticked, then subtract Sundays
    #                     if not person.get("included_sundays"):
    #                         number_of_days -= sum(1 for d in range((valid_to_date - valid_from_date).days + 1)
    #                                             if (valid_from_date + timedelta(days=d)).weekday() == 6)

    #                     # Check if consider_holiday_list is ticked, then subtract holidays
    #                     if person.get("consider_holiday_list") and holiday_dates:
    #                         holidays_in_range = sum(
    #                             1 for holiday in holiday_dates
    #                             if valid_from_date <= holiday <= valid_to_date
    #                         )
    #                         number_of_days -= holidays_in_range

    #                     # Ensure number_of_days does not go below zero
    #                     number_of_days = max(0, number_of_days)

    #                     # Fetch daily target and calculate total target
    #                     daily_target = person["target"]
    #                     total_target = daily_target * number_of_days

    #                 row = {
    #                     "sales_person_name": person["sales_person_name"],
    #                     "custom_employee_designation": sales_person_details[0]["custom_employee_designation"],
    #                     "location_type": location_type,
    #                     "location_name": location_name,
    #                     "target": total_target,
    #                     "target_achieved": 0,
    #                     "date": today_str,
    #                     "item_group": person["item_group"],
    #                     "brand": person["brand"],
    #                     "uom": person["uom"],
    #                 }
    #                 # Flag to track if any sales orders are matched
    #                 has_sales_order = False

    #                 # Loop through all sales orders to calculate target achieved
    #                 for order in sales_orders:
    #                     sales_team_entries = frappe.get_all(
    #                         "Sales Team",
    #                         filters={"parent": order["name"]},
    #                         fields=["sales_person"],
    #                     )

    #                     for sales_team_entry in sales_team_entries:
    #                         if sales_team_entry["sales_person"] == sales_person_name:
    #                             has_sales_order = (
    #                                 True  # Mark that this salesperson has sales orders
    #                             )

    #                             # Fetch all items in the sales order that match the salesperson
    #                             sales_order_items = frappe.get_all(
    #                                 "Sales Order Item",
    #                                 filters={"parent": order["name"]},
    #                                 fields=[
    #                                     "qty",
    #                                     "uom",
    #                                     "brand",
    #                                     "item_group",
    #                                     "item_code",
    #                                     "stock_qty",
    #                                 ],
    #                             )

    #                             for item in sales_order_items:
    #                                 if (
    #                                     item["item_group"] == person["item_group"]
    #                                     and item["brand"] == person["brand"]
    #                                 ):

    #                                     # Check UOMs
    #                                     if item["uom"] == person["uom"]:
    #                                         # If UOMs match, use the quantity directly
    #                                         total_qty = item["qty"]
    #                                     else:
    #                                         if (
    #                                             person["uom"] == "Nos"
    #                                             and item["uom"] == "Box"
    #                                         ):
    #                                             # Use stock_qty directly from the Sales Order Item
    #                                             total_qty = item[
    #                                                 "stock_qty"
    #                                             ]  # Use stock_qty from Sales Order Item
    #                                             # print(
    #                                             #     f"Using stock_qty: {total_qty} for {item['item_code']}"
    #                                             # )
    #                                         else:

    #                                             # UOMs do not match, convert quantity using UOM conversion table
    #                                             uom_conversion = frappe.get_all(
    #                                                 "UOM Conversion Detail",
    #                                                 filters={
    #                                                     "parent": item["item_code"],
    #                                                     "uom": person["uom"],
    #                                                 },
    #                                                 fields=["conversion_factor"],
    #                                             )

    #                                             # print("uom_conversion", uom_conversion)

    #                                             if uom_conversion:
    #                                                 conversion_factor = uom_conversion[
    #                                                     0
    #                                                 ]["conversion_factor"]
    #                                                 total_qty = (
    #                                                     item["qty"] / conversion_factor
    #                                                 )
    #                                                 # print(
    #                                                 #     f"Converting {item['qty']} {item['uom']} to {total_qty} {person['uom']} using conversion factor {conversion_factor}"
    #                                                 # )
    #                                             else:
    #                                                 # print(
    #                                                 #     f"No conversion factor found for {item['uom']} to {person['uom']}"
    #                                                 # )
    #                                                 total_qty = 0

    #                                     # Update target_achieved for this salesperson
    #                                     row["target_achieved"] += total_qty
    #                                     # print(
    #                                     #     f"Updated target_achieved: {row['target_achieved']}"
    #                                     # )

    #                 # If no sales orders were found for the salesperson, target_achieved remains 0
    #                 if not has_sales_order:
    #                     print(
    #                         f"No sales orders found for {sales_person_name}. Setting target_achieved to 0."
    #                     )

    #                 # Ensure target_achieved does not exceed the target
    #                 if row["target_achieved"] > row.get("target", 0):
    #                     row["target_achieved"] = row["target_achieved"]
    #                 # Append the row for this specific item_group, brand, uom combination
    #                 data.append(row)

    #                 # Accumulate the total targets
    #                 total_lead_target += row.get("target", 0)
    #                 total_target_archieved += row.get("target_achieved", 0)

    #         # Add a total row if there is data
    #         if data:
    #             total_row = {
    #                 "sales_person_name": "<b>Total</b>",
    #                 "date": "",
    #                 "item_group": "",
    #                 "brand": "",
    #                 "uom": "",
    #                 "target": f"{total_lead_target}",
    #                 "target_achieved": f"{total_target_archieved}",
    #             }
    #             data.append(total_row)


    else:

        # "Today" case (default behavior)
        start_of_day = f"{today_str} 00:00:00"
        end_of_day = f"{today_str} 23:59:59"
            # number_of_days = 1

        # print("start_of_day", start_of_day)
        # print("end_of_day", end_of_day)
        columns = [
            {
                "label": "Sales Person Name",
                "fieldname": "sales_person_name",
                "fieldtype": "Data",
                "width": 150,
            },
                {
                    "label": "Employee Code",
                    "fieldname": "employee_code",
                    "fieldtype": "Data",
                    "width": 150,
                },
            {
                "label": "Area Location Type",
                "fieldname": "location_type",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Area Location Name",
                "fieldname": "location_name",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Employee Designation",
                "fieldname": "custom_employee_designation",
                "fieldtype": "Data",
                "width": 250,
            },
            {"label": "Date", "fieldname": "date", "fieldtype": "Date", "width": 150},
            {
                "label": "Item Group",
                "fieldname": "item_group",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Brand",
                "fieldname": "brand",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "UOM",
                "fieldname": "uom",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Item Group Target",
                "fieldname": "target",
                "fieldtype": "Data",
                "width": 150,
            },
            {
                "label": "Item Group Achieved",
                "fieldname": "target_achieved",
                "fieldtype": "Data",
                "width": 150,
            },
        ]

        if selected_sales_person:
            if sales_person_data.get(selected_sales_person):
                sales_person_names = [
                    selected_sales_person
                ] + get_all_child_sales_persons(selected_sales_person)
            else:

                sales_person_names = [selected_sales_person]
        else:

            sales_person_names = list(sales_person_data.keys())

        # print("Filtered Sales Person Names:", sales_person_names)

        # data = frappe.get_all(
        #     "Daily Item Group Target",
        #     filters={
        #         "parent": ["in", sales_person_names],
        #         "date": ["<=", today_str],
        #         "to_date": [">=", today_str],
        #     },
        #     fields=[
        #         "parent as sales_person_name",
        #         "date",
        #         "to_date",
        #         "target",
        #         "item_group",
        #         "brand",
        #         "uom",
        #     ],
        # )

        sales_orders = frappe.get_all(
            "Sales Order",
            filters={
                "creation": ["between", [start_of_day, end_of_day]],
            },
            fields=["name", "owner", "creation"],
        )

        # print("sales_orders", sales_orders)
        # total_lead_target = 0
        # total_target_archieved = 0

        data = []
        if not sales_orders:
            print("No sales orders found. Skipping sales person checks.")
        else:
            for sales_person_name in sales_person_names:
                person_data_filters = {
                    "parent": sales_person_name,
                    "date": ["<=", today_str],
                    "to_date": [">=", today_str],
                }

                if item_group:
                    person_data_filters["item_group"] = item_group

                if brand:
                    person_data_filters["brand"] = brand

                # if location_type:
                #     person_data_filters["location_type"] = location_type

                    

                sales_person_details = frappe.get_all(
                    "Sales Person",
                    filters={"name": sales_person_name},
                    fields=["custom_employee_designation", "employee"],
                )


                employee_name = sales_person_details[0].get("employee")
                
                if employee_name:
                    employee_data = frappe.get_value("Employee", {"name": employee_name}, "holiday_list , custom_unique_id")


                    print("employee_data \n\n\n\n\n",employee_data)
                    
                    if employee_data:
                        # print("employee_data:", employee_data)

                        holiday_list = frappe.get_doc("Holiday List", employee_data[0]["holiday_list"])
                        # print("holiday_list:", holiday_list.holidays)

                        holiday_dates = [holiday_entry.get("holiday_date") for holiday_entry in holiday_list.holidays]
                else:
                    # print(f"Salesperson {sales_person_name} has no associated employee data.")
                    employee_data = None 
                    holiday_dates = []

                # Fetch location details for the salesperson
                sales_person_data_filters = {"sales_person_name": sales_person_name}
                location_details = frappe.get_all(
                    "Sales Person",
                    filters=sales_person_data_filters,
                    fields=[
                        "custom_location_list.location_type",
                        "custom_location_list.location_name",   
                    ],
                )

                unique_location_types = set()
                location_names = []

                for location in location_details:
                    if location["location_type"] is not None:
                        unique_location_types.add(location["location_type"])
                        location_names.append(location["location_name"])

                location_type = ", ".join(unique_location_types)
                location_name = ", ".join(location_names)

                # Fetch the Daily Item Group Target data
                person_data = frappe.get_all(
                    "Daily Item Group Target",
                    filters=person_data_filters,
                    fields=[
                        "parent as sales_person_name",
                        "target",
                        "item_group",
                        "brand",
                        "uom",
                        "date",
                        "to_date",
                        "included_sundays",
                        "consider_holiday_list"
                    ],
                )

                # print("person_data:", person_data)

                for person in person_data:
                   

                    row = {
                        "sales_person_name": person["sales_person_name"],
                        "custom_employee_designation": sales_person_details[0]["custom_employee_designation"],
                        "location_type": location_type,
                        "location_name": location_name,
                        "target": person["target"],
                        "target_achieved": 0,
                        "date": today_str,
                        "item_group": person["item_group"],
                        "brand": person["brand"],
                        "uom": person["uom"],
                        "employee_code": employee_data[0]["custom_unique_id"]
                    }
                    # Flag to track if any sales orders are matched
                    has_sales_order = False

                    # Loop through all sales orders to calculate target achieved
                    for order in sales_orders:
                        sales_team_entries = frappe.get_all(
                            "Sales Team",
                            filters={"parent": order["name"]},
                            fields=["sales_person"],
                        )

                        for sales_team_entry in sales_team_entries:
                            if sales_team_entry["sales_person"] == sales_person_name:
                                has_sales_order = (
                                    True  # Mark that this salesperson has sales orders
                                )

                                # Fetch all items in the sales order that match the salesperson
                                sales_order_items = frappe.get_all(
                                    "Sales Order Item",
                                    filters={"parent": order["name"]},
                                    fields=[
                                        "qty",
                                        "uom",
                                        "brand",
                                        "item_group",
                                        "item_code",
                                        "stock_qty",
                                    ],
                                )

                                for item in sales_order_items:
                                    if (
                                        item["item_group"] == person["item_group"]
                                        and item["brand"] == person["brand"]
                                    ):

                                        # Check UOMs
                                        if item["uom"] == person["uom"]:
                                            # If UOMs match, use the quantity directly
                                            total_qty = item["qty"]
                                        else:
                                            if (
                                                person["uom"] == "Nos"
                                                and item["uom"] == "Box"
                                            ):
                                                # Use stock_qty directly from the Sales Order Item
                                                total_qty = item[
                                                    "stock_qty"
                                                ]  # Use stock_qty from Sales Order Item
                                                # print(
                                                #     f"Using stock_qty: {total_qty} for {item['item_code']}"
                                                # )
                                            else:

                                                # UOMs do not match, convert quantity using UOM conversion table
                                                uom_conversion = frappe.get_all(
                                                    "UOM Conversion Detail",
                                                    filters={
                                                        "parent": item["item_code"],
                                                        "uom": person["uom"],
                                                    },
                                                    fields=["conversion_factor"],
                                                )

                                                # print("uom_conversion", uom_conversion)

                                                if uom_conversion:
                                                    conversion_factor = uom_conversion[
                                                        0
                                                    ]["conversion_factor"]
                                                    total_qty = (
                                                        item["qty"] / conversion_factor
                                                    )
                                                    # print(
                                                    #     f"Converting {item['qty']} {item['uom']} to {total_qty} {person['uom']} using conversion factor {conversion_factor}"
                                                    # )
                                                else:
                                                    # print(
                                                    #     f"No conversion factor found for {item['uom']} to {person['uom']}"
                                                    # )
                                                    total_qty = 0

                                        # Update target_achieved for this salesperson
                                        row["target_achieved"] += total_qty
                                        # print(
                                        #     f"Updated target_achieved: {row['target_achieved']}"
                                        # )

                    # If no sales orders were found for the salesperson, target_achieved remains 0
                    if not has_sales_order:
                        print(
                            f"No sales orders found for {sales_person_name}. Setting target_achieved to 0."
                        )

                    # Ensure target_achieved does not exceed the target
                    if row["target_achieved"] > row.get("target", 0):
                        row["target_achieved"] = row["target_achieved"]
                    # Append the row for this specific item_group, brand, uom combination
                    data.append(row)

                    # Accumulate the total targets
                    total_lead_target += row.get("target", 0)
                    total_target_archieved += row.get("target_achieved", 0)

            # Add a total row if there is data
            if data:
                total_row = {
                    "sales_person_name": "<b>Total</b>",
                    "date": "",
                    "item_group": "",
                    "brand": "",
                    "uom": "",
                    "target": f"{total_lead_target}",
                    "target_achieved": f"{total_target_archieved}",
                }
                data.append(total_row)

        # print("Final data with total row:", data)

        #     total_lead_target += row.get("target", 0)
        #     total_target_archieved += row.get("target_achieved", 0)

        # if len(data) > 1:
        #     total_row = {
        #         "sales_person_name": "<b>Total Item Group Target</b>",
        #         "quarter_start_date": "",
        #         "quarter_end_date": "",
        #         "target": f"{total_lead_target}",
        #         "target_achieved": f"{total_target_archieved}",
        #     }

        #     # Append the total row to the data
        #     data.append(total_row)

    # Apply formatting for target achieved
    for row in data:
        allocated_target = float(row.get("target", 0))
        target_achieved = float(row.get("target_achieved", 0))

        if allocated_target <= target_achieved:
            row["target_achieved"] = f'<p style="color: green;">{target_achieved}</p>'
        else:
            row["target_achieved"] = f'<p style="color: red;">{target_achieved}</p>'

    return columns, data


def get_all_child_sales_persons(parent_name):
    """Recursive function to get all child sales persons for a given parent."""
    # Fetch direct children of the parent
    child_sales_persons = frappe.get_list(
        "Sales Person",
        filters={
            "parent_sales_person": parent_name
        },  # Assuming 'parent_sales_person' links to the parent
        fields=["name"],
    )

    # Initialize a list with the direct children
    all_children = [child["name"] for child in child_sales_persons]

    # Recursively get children of each child
    for child in child_sales_persons:
        all_children.extend(get_all_child_sales_persons(child["name"]))

    return all_children


# def calculate_quantity(item, person):
#     if item["uom"] == person["uom"]:
#         return item["qty"]
#     elif person["uom"] == "Nos" and item["uom"] == "Box":
#         return item["stock_qty"]  # Use stock_qty from Sales Order Item
#     else:
#         # UOM conversion logic here
#         uom_conversion = frappe.get_all(
#             "UOM Conversion Detail",
#             filters={"parent": item["item_code"], "uom": person["uom"]},
#             fields=["conversion_factor"],
#         )

#         if uom_conversion:
#             conversion_factor = uom_conversion[0]["conversion_factor"]
#             total_qty = item["qty"] / conversion_factor
#             print(
#                 f"Converting {item['qty']} {item['uom']} to {total_qty} {person['uom']} using conversion factor {conversion_factor}"
#             )
#             return total_qty
#         else:
#             print(f"No conversion factor found for {item['uom']} to {person['uom']}")
#             return 0
