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

if __name__ == "__main__":
    print("MCP server running on stdio (for MCP clients)")
    mcp.run(transport="stdio")