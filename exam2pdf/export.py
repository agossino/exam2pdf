from pathlib import Path
from typing import Iterator
from .rlwrapper import PDFDoc
from .utility import ItemLevel, Item


class RLInterface:
    def __init__(self, input_generator: Iterator[Item]):
        """This class print a two nesting level series of items in pdf.
        """
        self._input = input_generator

    def build(self, output_file: Path, style: str = None, **kwargs) -> None:
        doc = PDFDoc(output_file, style, **kwargs)
        try:
            item = next(self._input)
            assert (
                item.item_level == ItemLevel.top
            ), "The first ItemLevel must be top"
            doc.add_item(item)
            while True:
                item = next(self._input)
                if item.item_level == ItemLevel.top:
                    doc.add_item(item)
                else:
                    doc.add_sub_item(item)
        except StopIteration:
            doc.build()
