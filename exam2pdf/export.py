from pathlib import Path
from typing import Iterator
from .rlwrapper import PDFDoc
from .utility import ItemLevel, Item


class RLInterface:
    def __init__(
        self,
        input_generator: Iterator[Item],
        output_file: Path,
        page_heading: str,
        page_footer: str,
        top_item_bullet_type: str,
        sub_item_bullet_type: str,
        **kwargs
    ):
        """This class print a two nesting level series of items in pdf.
        """
        self._input = input_generator
        self._doc = PDFDoc(
            output_file,
            first_page_header=page_heading,
            page_footer=page_footer,
            later_page_header=page_heading,
            top_item_bullet_type=top_item_bullet_type,
            sub_item_bullet_type=sub_item_bullet_type,
            **kwargs
        )

    def build(self) -> None:
        try:
            item = next(self._input)
            assert item.item_level == ItemLevel.top, "The first ItemLevel must be top"
            self._doc.add_item(item)
            while True:
                item = next(self._input)
                if item.item_level == ItemLevel.top:
                    self._doc.add_item(item)
                else:
                    self._doc.add_sub_item(item)
        except StopIteration:
            self._doc.build()
