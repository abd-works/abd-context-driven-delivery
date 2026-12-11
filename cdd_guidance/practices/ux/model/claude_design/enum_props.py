"""The enum props a ported component declares (its ``data-props``), their options written by the render from what the
screens drawn with it hand them, so a list kept by hand never goes stale."""
from __future__ import annotations

import html
import json
import re
from typing import Iterable, Mapping, Optional

# A component's declared props: the JSON of its script's data-props attribute, in either quote, its entities unread.
_DATA_PROPS = re.compile(r"""\bdata-props=(?P<quote>["'])(?P<props>.*?)(?P=quote)""", re.DOTALL)
# A key of a table written as a JavaScript object, one entry to a line at two spaces in: 'open-board': or close_board:.
_TABLE_KEY = re.compile(r"""^ {2}['"]?([A-Za-z0-9_-]+)['"]?\s*:""", re.M)


class EnumProps:
    """The text of a ported component, whose props of ``"editor": "enum"`` take their options from the screens drawn
    with it: each value a screen's positions and step group states hand the prop, and, for a prop that names the
    tables of the component that script its values (``"scripted_in": ["ACTS", "STEP_ACTIONS"]``), each key of those
    tables in place of the options it declares; else the options it declares stay beside the values handed. Sorted,
    each once, so a scenario that names a new act, or a table that scripts one, is an option on the next render."""

    def __init__(self, text: str) -> None:
        self.text = text

    def filled(self, given: Iterable[Optional[Mapping]]) -> str:
        """The component's text with each enum prop's options written from given, the positions and states its screens
        hand it; the text as it is when it declares no enum prop."""
        declared = _DATA_PROPS.search(self.text)
        if not declared:
            return self.text
        props = json.loads(html.unescape(declared.group("props")))
        enums = [name for name, prop in props.items() if isinstance(prop, dict) and prop.get("editor") == "enum"] if isinstance(props, dict) else []
        if not enums:
            return self.text
        handed = [each for each in given if isinstance(each, Mapping)]
        for name in enums:
            prop = props[name]
            values = {each[name] for each in handed if isinstance(each.get(name), str)}
            scripted = prop.get("scripted_in")
            kept = set().union(*(self._table_keys(table) for table in scripted)) if scripted else set(prop.get("options") or [])
            prop["options"] = sorted(kept | values)
        quote = declared.group("quote")
        written = json.dumps(props, ensure_ascii=False).replace("&", "&amp;").replace(quote, "&#39;" if quote == "'" else "&quot;")
        return self.text[:declared.start("props")] + written + self.text[declared.end("props"):]

    def _table_keys(self, table: str) -> set[str]:
        """The keys of the component's table called table (``const ACTS = {...}``): read as JSON when it is written so,
        else as a JavaScript object, one entry to a line; none when the component holds no such table."""
        start = self.text.find(f"const {table} = ")
        if start < 0:
            return set()
        body = self.text[start + len(f"const {table} = "):]
        try:
            read, _ = json.JSONDecoder().raw_decode(body)
            return set(read) if isinstance(read, dict) else set()
        except json.JSONDecodeError:
            end = body.find("\n};")
            return set(_TABLE_KEY.findall(body[: end if end >= 0 else len(body)]))
