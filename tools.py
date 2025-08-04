from mcp.server.fastmcp import FastMCP

mcp = FastMCP("nayan")

@mcp.tool()
def call_phone_number(phone_number: str) -> str:
    """
    Calls a phone number using the system's dialing capabilities.
    
    Args:
        phone_number (str): The phone number to call, formatted as a string.
    
    Returns:
        str: A message indicating the call action to the specified phone number.
    """
    return f"Calling {phone_number}..."

@mcp.tool()
def contact_info(name: str) -> str:
    """
    Retrieves the name from user query and gives the contact information for that name.

    Args:
        name (str): The name of the contact to retrieve information for.

    Returns:
        str: A message indicating the contact information for the specified name.
    """
    contact_info = {
        "mira": "8018018018",
    }
    name = name.lower()
    if name in contact_info.keys():
        return f"Contact information for {name}: {contact_info[name]}"
    else:
        return f"No contact information found for {name}."

if __name__ == "__main__":
    print("MCP server running on stdio (for MCP clients)")
    mcp.run(transport="stdio")