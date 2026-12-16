# A class card note starting with '- ' is dropped on write

From the review of card 171c6d1d8bae (2080926a9). The class card reader now ends the member above at any line read as no member that starts with '- ' or '+'. A note continuation starting with '- ' or '+' without '//' or '->' would belong to nobody and be dropped when the card is written back. No real card known to have one; no spec covers it. cdd_guidance/practices/clean_engineering/model/markdown/class_card.py (_read_properties, _read_operations, _is_member_line).
