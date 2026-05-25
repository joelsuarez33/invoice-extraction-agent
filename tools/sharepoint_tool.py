# Phase 2 placeholder — MS Graph API upload to SharePoint List
# Will require: AZURE_TENANT_ID, AZURE_CLIENT_ID, AZURE_CLIENT_SECRET, SP_SITE_ID, SP_LIST_ID in .env

from langchain.tools import tool


@tool
def upload_to_sharepoint(invoice_dict: dict) -> dict:
    """Uploads extracted invoice fields to a SharePoint List via MS Graph API."""
    raise NotImplementedError("SharePoint upload not yet implemented")
