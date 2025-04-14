# # Copyright (c) 2024, Sanskar and contributors
# # For license information, please see license.txt

import frappe
from frappe.model.mapper import get_mapped_doc
from frappe.model.document import Document
from datetime import datetime, timedelta
import calendar
from collections import defaultdict


class SalesPersonTargetAllocation(Document):

    def after_insert(self):
        # if self.sales_person is not None and self.type == "Regular":
        #     frappe.enqueue(
        #         method="padmavati_crm.padmavati_crm.doctype.sales_person_target_allocation.sales_person_target_allocation.update_sales_person_for_regular",
        #         queue="long",
        #         is_async=True,
        #         sales_person_name=self.sales_person,
        #         total_distribution_days=self.total_distribution_days,
        #         lead_target=self.lead_target,
        #         from_date=self.from_date,
        #         to_date=self.to_date,
        #         include_sundays=self.include_sundays,
        #         consider_holiday_list=self.consider_holiday_list,
        #         HolidayList=self.holiday_list,
        #         country=self.country,
        #         get_total_days=self.get_the_total_days_of_distribution(),
        #         item_target_table=self.item_target_table,
        #     )

        #  ********************************************************************************************************* #
        #  **************************** Will only Execute for Urgent Distribution ********************************** #
        if self.sales_person is not None and self.type == "Urgent":
            frappe.enqueue(
                method="padmavati_crm.padmavati_crm.doctype.sales_person_target_allocation.sales_person_target_allocation.update_sales_person_for_urgent",
                queue="long",
                is_async=True,
                sales_person_name=self.sales_person,
                lead_target=self.lead_target,
                from_date=self.from_date,
                to_date=self.to_date,
                type=self.type,
                include_sundays=self.include_sundays,
                consider_holiday_list=self.consider_holiday_list,
                HolidayList=self.holiday_list,
                item_target_table=self.item_target_table,
            )


@frappe.whitelist()
def update_sales_person_for_urgent(
    sales_person_name,
    lead_target,
    from_date,
    to_date,
    type,
    include_sundays,
    consider_holiday_list,
    item_target_table,
    HolidayList,
):
    sales_person_record = frappe.get_doc("Sales Person", sales_person_name)
    from_date = datetime.strptime(from_date, "%Y-%m-%d").date()
    to_date = datetime.strptime(to_date, "%Y-%m-%d").date()
    updated_ItemGroupDetails = []
    updated_LeadDetails = []
    if sales_person_record:
        if sales_person_record.get("custom_daily_item_group_details"):
            for item in sales_person_record.get("custom_daily_item_group_details", []):
                item_start_date = item.get("date")
                item_end_date = item.get("to_date")
                if item_start_date <= to_date and item_end_date >= from_date:
                    if item_start_date < from_date:
                        updated_ItemGroupDetails.append(
                            {
                                "item_group": item.get("item_group"),
                                "uom": item.get("uom"),
                                "date": item_start_date,
                                "to_date": (from_date - timedelta(days=1)),
                                "target_type": item.get("target_type"),
                                "target": item.get("target"),
                                "included_sundays": item.get("included_sundays"),
                                "consider_holiday_list": item.get(
                                    "consider_holiday_list"
                                ),
                                "holiday_list": item.get("holiday_list"),
                            }
                        )
                    for newItemData in item_target_table:
                        updated_ItemGroupDetails.append(
                            {
                                "item_group": newItemData.get("item_group"),
                                "uom": newItemData.get("uom"),
                                "date": from_date,
                                "to_date": to_date,
                                "target_type": type,
                                "target": newItemData.get("quantity"),
                                "included_sundays": include_sundays,
                                "consider_holiday_list": consider_holiday_list,
                                "holiday_list": HolidayList,
                            }
                        )
                    if item_end_date > to_date:
                        updated_ItemGroupDetails.append(
                            {
                                "item_group": item.get("item_group"),
                                "uom": item.get("uom"),
                                "date": (to_date + timedelta(days=1)),
                                "to_date": item_end_date,
                                "target_type": item.get("target_type"),
                                "target": item.get("target"),
                                "included_sundays": item.get("included_sundays"),
                                "consider_holiday_list": item.get(
                                    "consider_holiday_list"
                                ),
                                "holiday_list": item.get("holiday_list"),
                            }
                        )
                else:
                    updated_ItemGroupDetails.append(item)
        else:
            for newItemData in item_target_table:
                updated_ItemGroupDetails.append(
                    {
                        "item_group": newItemData.get("item_group"),
                        "uom": newItemData.get("uom"),
                        "date": from_date,
                        "to_date": to_date,
                        "target_type": type,
                        "target": newItemData.get("quantity"),
                        "included_sundays": include_sundays,
                        "consider_holiday_list": consider_holiday_list,
                        "holiday_list": HolidayList,
                    }
                )
        if sales_person_record.get("custom_lead"):
            for item in sales_person_record.get("custom_lead", []):
                item_start_date = item.get("date")
                item_end_date = item.get("to")
                if item_start_date <= to_date and item_end_date >= from_date:
                    if item_start_date < from_date:
                        updated_LeadDetails.append(
                            {
                                "date": item_start_date,
                                "to": (from_date - timedelta(days=1)),
                                "target_type": item.get("target_type"),
                                "target": item.get("target"),
                                "included_sundays": item.get("included_sundays"),
                                "consider_holiday_list": item.get(
                                    "consider_holiday_list"
                                ),
                                "holiday_list": item.get("holiday_list"),
                            }
                        )
                    updated_LeadDetails.append(
                        {
                            "date": from_date,
                            "to": to_date,
                            "target_type": "Urgent",
                            "target": lead_target,
                            "included_sundays": include_sundays,
                            "consider_holiday_list": consider_holiday_list,
                            "holiday_list": HolidayList,
                        }
                    )
                    if item_end_date > to_date:
                        updated_LeadDetails.append(
                            {
                                "date": (to_date + timedelta(days=1)),
                                "to": item_end_date,
                                "target_type": item.get("target_type"),
                                "target": item.get("target"),
                                "included_sundays": item.get("included_sundays"),
                                "consider_holiday_list": item.get(
                                    "consider_holiday_list"
                                ),
                                "holiday_list": item.get("holiday_list"),
                            }
                        )
                else:
                    updated_LeadDetails.append(item)
        else:
            updated_LeadDetails.append(
                {
                    "date": from_date,
                    "to_date": to_date,
                    "target_type": type,
                    "target": lead_target,
                    "included_sundays": include_sundays,
                    "consider_holiday_list": consider_holiday_list,
                    "holiday_list": HolidayList,
                }
            )
        sales_person_record.set("custom_daily_item_group_details", [])
        sales_person_record.set("custom_lead", [])
        sales_person_record.set(
            "custom_daily_item_group_details", updated_ItemGroupDetails
        )
        sales_person_record.set("custom_lead", updated_LeadDetails)
        sales_person_record.save()
        frappe.db.commit()
    else:
        pass
