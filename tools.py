"""Gemini tool definitions and handler."""

# --- Tool Definitions for Gemini Live API ---
# No hard tool limit: 128 (Vertex AI) / 512 (AI Studio). Recommended 10-20 for quality.

SAVE_ITEM_TOOL = {
    "name": "save_item",
    "description": (
        "Save a product from the screen to the shopping list. "
        "Extract ALL visible details: name, price, URL, website, and category-specific details. "
        "Call this when the user says 'save this', 'track this', 'add this one', 'record this'."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "name": {
                "type": "STRING",
                "description": "Product name or title as shown on screen",
            },
            "price": {
                "type": "STRING",
                "description": "Price as shown, including currency symbol (e.g. '$1,349.00')",
            },
            "url": {
                "type": "STRING",
                "description": "Product URL visible in the browser address bar",
            },
            "site": {
                "type": "STRING",
                "description": "Website name (e.g. 'Amazon', 'eBay', 'Zillow')",
            },
            "details": {
                "type": "STRING",
                "description": (
                    "JSON string of category-specific details extracted from screen. "
                    "For telescopes: aperture, focal_length, mount_type. "
                    "For cars: make, model, year, mileage, location. "
                    "For houses: bedrooms, bathrooms, sqft, location. "
                    "Include whatever relevant details are visible."
                ),
            },
        },
        "required": ["name", "price"],
    },
}

MANAGE_SESSION_TOOL = {
    "name": "manage_session",
    "description": (
        "Manage shopping sessions. "
        "'start' begins a new session with a category, "
        "'end' finishes the current session, "
        "'status' checks current session info, "
        "'sync_sheet' syncs current items to Google Sheets."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {
                "type": "STRING",
                "description": "One of: 'start', 'end', 'status', 'sync_sheet'",
            },
            "category": {
                "type": "STRING",
                "description": (
                    "Shopping category for 'start' action. One of: "
                    "'telescopes', 'cars', 'houses', 'electronics', "
                    "'flights', 'furniture', 'general'"
                ),
            },
            "session_name": {
                "type": "STRING",
                "description": "Optional custom name for the session",
            },
        },
        "required": ["action"],
    },
}

LIST_ITEMS_TOOL = {
    "name": "list_items",
    "description": (
        "List all saved items in the current shopping session. "
        "Call when the user asks 'what have I saved?', 'show my list', 'how many items?'."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "format": {
                "type": "STRING",
                "description": "Response format: 'summary' for names and prices only, 'detailed' for all fields",
            },
        },
        "required": [],
    },
}

COMPARE_ITEMS_TOOL = {
    "name": "compare_items",
    "description": (
        "Compare two saved items side by side. "
        "Call when the user says 'compare these', 'which is better', 'compare item 1 and 3'."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "item1": {
                "type": "STRING",
                "description": "First item: item number (e.g. '1') or name substring",
            },
            "item2": {
                "type": "STRING",
                "description": "Second item: item number (e.g. '2') or name substring",
            },
        },
        "required": ["item1", "item2"],
    },
}

REMOVE_ITEM_TOOL = {
    "name": "remove_item",
    "description": (
        "Remove an item from the shopping list. "
        "Call when the user says 'remove that one', 'delete item 2', 'take off the Celestron'."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "identifier": {
                "type": "STRING",
                "description": "Item to remove: item number (e.g. '2') or name substring",
            },
        },
        "required": ["identifier"],
    },
}

ALL_TOOLS = [{"function_declarations": [
    SAVE_ITEM_TOOL,
    MANAGE_SESSION_TOOL,
    LIST_ITEMS_TOOL,
    COMPARE_ITEMS_TOOL,
    REMOVE_ITEM_TOOL,
]}]


async def handle_tool_call(name: str, args: dict, store, signals) -> str:
    """Dispatch a tool call to the appropriate store method."""
    if name == "save_item":
        signals.save_processing.emit()
        item = store.save_item(
            name=args.get("name", "Unknown Product"),
            price=args.get("price", "N/A"),
            url=args.get("url", ""),
            site=args.get("site", ""),
            details_json=args.get("details", "{}"),
        )
        signals.item_added.emit(item)
        return f"Saved item #{item.id}: {item.name} at {item.price} from {item.site}"

    elif name == "manage_session":
        action = args.get("action", "status")
        if action == "start":
            category = args.get("category", "general")
            session_name = args.get("session_name", "")
            result = store.start_session(category, session_name)
            signals.session_started.emit(category, session_name or category)
            return result
        elif action == "end":
            result = store.end_session()
            signals.session_ended.emit(result)
            return result
        elif action == "sync_sheet":
            signals.sheets_sync_requested.emit()
            return "Sync to Google Sheets requested. The user will see a confirmation dialog."
        elif action == "status":
            if store.current_session:
                s = store.current_session
                return f"Active session: {s.name} ({s.category}), {len(s.items)} items saved"
            return "No active session. Say 'start a session' to begin."

    elif name == "list_items":
        fmt = args.get("format", "summary")
        return store.get_items(detailed=(fmt == "detailed"))

    elif name == "compare_items":
        return store.compare_items(args.get("item1", "1"), args.get("item2", "2"))

    elif name == "remove_item":
        identifier = args.get("identifier", "")
        result, removed_id = store.remove_item(identifier)
        if removed_id is not None:
            signals.item_removed.emit(removed_id)
        return result

    return "Unknown tool"
