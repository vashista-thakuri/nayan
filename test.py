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

print(contact_info("Mira"))