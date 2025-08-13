from dataclasses import dataclass, field, replace
import logging
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Tuple, Union

from reportlab import platypus
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    ListFlowable,
    ListItem,
    Spacer,
    KeepTogether,
)
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import utils
from reportlab.lib.enums import TA_RIGHT

from .rl_features import XLine, mtoe_doc_ending

NON_BREAK_SP = "<div>&nbsp;</div>"


def get_image_size(file_name: Path) -> Tuple[int, int]:
    try:
        image_reader = utils.ImageReader(file_name)
    except OSError:
        logging.critical("OS Error reading %s", file_name)
        raise

    return image_reader.getSize()


def get_RL_image(
    file_name: Path,
    width: Optional[float] = None,
    height: Optional[float] = None,
) -> platypus.Image:
    return platypus.Image(file_name, width=width, height=height)


def get_std_aspect_image(file_name: Path, size: str = "x1"):

    """Return Image with original aspect and given width."""
    orig_width, orig_height = get_image_size(file_name)
    aspect = orig_height / float(orig_width)

    pattern = re.compile(
        r"(width|w|height|h|x)\s*(\d+\.\d+|\d+)", re.IGNORECASE
    )
    result = pattern.search(size)

    if result is not None:
        if result.groups()[0].lower() in ("w", "width"):
            width = float(result.groups()[1]) * mm
            return get_RL_image(
                Path(file_name),
                width=width,
                height=(width * aspect),
            )
        elif result.groups()[0].lower() in ("h", "height"):
            height = float(result.groups()[1]) * mm
            return get_RL_image(
                Path(file_name),
                width=height / aspect,
                height=height,
            )
        elif result.groups()[0].lower() == "x":
            factor = float(result.groups()[1])
            return get_RL_image(
                Path(file_name),
                width=orig_width * factor,
                height=orig_height * factor,
            )

    raise ValueError


@dataclass
class PDFSettings:
    first_page_header_text: str = ""
    first_page_header_right_text: str = ""
    later_page_header_text: str = ""
    later_page_header_right_text: str = ""
    footer_text: str = ""
    image_size: str = "x 1"

    top_item_bullet_type: str = "1"
    sub_item_bullet_type: str = "A"

    top_item_start: int = 1
    space_text_image: int = 10
    space_after_item: int = 20

    top_item_style: Dict[str, Any] = field(
        default_factory=lambda: {"leftIndent": 5, "fontName": "Helvetica-Bold"}
    )
    sub_item_style: Dict[str, Any] = field(
        default_factory=lambda: {"leftIndent": 5, "fontName": "Helvetica"}
    )

    doc_ending: Optional[Any] = None


class PDFDoc:
    """PDF Document builder based on Rerportlab. Designed for ordered/unordered lists,
    such as multi choice questions. Pictures can be inserted after questions and
    answers. Example:
    1 Which is the highest mountain in the world?
        A Mount Everest
        B Monte Bianco
        C Kilimanjaro
        D Mount Olympus
    """

    def __init__(
        self, output_file: Path, style: Optional[str] = None, **kwargs: Any
    ):
        self._file_name: str = str(output_file)
        if style == "MTOE":
            right_text = "data e sigla esaminando: ___________________________"
            self.settings = PDFSettings(
                first_page_header_right_text=right_text,
                later_page_header_right_text=right_text,
                footer_text="MTOE-F-2-10",
                doc_ending=mtoe_doc_ending,
            )
        elif style == "checker":
            self.settings = PDFSettings(
                top_item_bullet_type="A", sub_item_bullet_type="1"
            )
        else:
            self.settings = PDFSettings()

        self.settings = replace(self.settings, **kwargs)

        self._doc: List[ListFlowable, ...] = []
        self._in_progress_item: List[Union[ListFlowable, ListItem]] = []
        self._doc_template = SimpleDocTemplate(self._file_name)

    @property
    def separator(self):
        """question_set separator."""
        x0 = 0
        x1 = self._doc_template.width
        return XLine(x0, 0, x1, 0, thickness=0.1)

    def _build_in_progress_item(self):
        """Extend _doc with a list of two ListFlowable: an item container with
        zero or more sub item container and a separator."""
        question_set = ListFlowable(
            self._in_progress_item,
            bulletType=self.settings.top_item_bullet_type,
            start=self.settings.top_item_start,
        )
        self.settings.top_item_start += 1
        self._doc.extend([KeepTogether([question_set, self.separator])])

    def add_item(self, item):
        """First processes _in_progress_item if not empty,
        then create a new _in_progress_item with a top item container."""
        if len(self._in_progress_item) != 0:
            self._build_in_progress_item()
        self._in_progress_item = [
            self._build_item(item, **self.settings.top_item_style)
        ]

    def add_sub_item(self, item):
        """Add a sub item container to _in_progress_item."""
        item_list = self._build_item(item, **self.settings.sub_item_style)
        value = 1 if len(self._in_progress_item) == 1 else None
        self._in_progress_item.append(
            ListItem(
                item_list,
                bulletType=self.settings.sub_item_bullet_type,
                value=value,
            )
        )

    def _build_item(self, item, **style_options: Any) -> ListFlowable:
        """Build an item container."""
        item_style = ParagraphStyle(
            "Normal", spaceAfter=self.settings.space_text_image, **style_options
        )
        # style = Style(spaceAfter=self._space_text_image, **style_options)
        space = Spacer(1, self.settings.space_after_item)
        if item.image != Path("."):
            image = get_std_aspect_image(
                item.image, size=self.settings.image_size
            )
            question = [
                Paragraph(item.text + NON_BREAK_SP, item_style),
                image,
                space,
            ]
        else:
            question = [Paragraph(item.text, item_style), space]
        return ListFlowable(
            question, leftIndent=0, bulletType="bullet", start=""
        )

    def build(self):
        """Save _doc in a file."""
        if len(self._in_progress_item) != 0:
            self._build_in_progress_item()

        if self.settings.doc_ending is not None:
            self._doc.extend(self.settings.doc_ending)  # TODO: mtoe

        self._doc_template.build(
            self._doc,
            onFirstPage=self._first_page_head,
            onLaterPages=self._later_page_head,
            canvasmaker=NumberedCanvas,
        )

    def _first_page_head(self, actual_canvas, doc):
        # Save the state of our canvas so we can draw on it
        actual_canvas.saveState()
        normal_style = ParagraphStyle("Normal")

        # Header
        header = Paragraph(self.settings.first_page_header_text, normal_style)
        width, height = header.wrap(doc.width, doc.topMargin)
        header.drawOn(
            actual_canvas,
            doc.leftMargin,
            doc.height + doc.bottomMargin + doc.topMargin / 2 - height,
        )

        # TODO different aligned text in heading
        # text = "right heading example (if ok remove from rlwrapper.py _later_page head()"
        right_align_style = ParagraphStyle("Normal", alignment=TA_RIGHT)
        right_header = Paragraph(
            self.settings.first_page_header_right_text, right_align_style
        )
        width, height = right_header.wrap(doc.width, doc.topMargin)
        right_header.drawOn(
            actual_canvas,
            doc.leftMargin,
            doc.height + doc.bottomMargin + doc.topMargin / 2 - height,
        )

        y = doc.height + doc.bottomMargin
        actual_canvas.line(doc.leftMargin, y, doc.leftMargin + doc.width, y)

        # Footer
        footer = Paragraph(self.settings.footer_text, right_align_style)
        width, height = footer.wrap(doc.width, doc.bottomMargin)
        footer.drawOn(
            actual_canvas, doc.leftMargin, doc.bottomMargin / 2 + height
        )

        y = doc.bottomMargin
        actual_canvas.line(doc.leftMargin, y, doc.leftMargin + doc.width, y)

        # Release the canvas
        actual_canvas.restoreState()

    def _later_page_head(self, actual_canvas, doc):
        # Save the state of our canvas so we can draw on it
        actual_canvas.saveState()
        normal_style = ParagraphStyle("Normal")

        # Header
        header = Paragraph(self.settings.later_page_header_text, normal_style)
        width, height = header.wrap(doc.width, doc.topMargin)
        header.drawOn(
            actual_canvas,
            doc.leftMargin,
            doc.height + doc.bottomMargin + doc.topMargin / 2 - height,
        )

        # TODO different aligned text in heading
        # text = "right heading example (if ok remove from rlwrapper.py _later_page head()"
        right_align_style = ParagraphStyle("Normal", alignment=TA_RIGHT)
        right_header = Paragraph(
            self.settings.later_page_header_right_text, right_align_style
        )
        width, height = right_header.wrap(doc.width, doc.topMargin)
        right_header.drawOn(
            actual_canvas,
            doc.leftMargin,
            doc.height + doc.bottomMargin + doc.topMargin / 2 - height,
        )

        y = doc.height + doc.bottomMargin
        actual_canvas.line(doc.leftMargin, y, doc.leftMargin + doc.width, y)

        # Footer
        footer = Paragraph(self.settings.footer_text, right_align_style)
        width, height = footer.wrap(doc.width, doc.bottomMargin)
        footer.drawOn(
            actual_canvas, doc.leftMargin, doc.bottomMargin / 2 + height
        )

        y = doc.bottomMargin
        actual_canvas.line(doc.leftMargin, y, doc.leftMargin + doc.width, y)

        # Release the canvas
        actual_canvas.restoreState()


class NumberedCanvas(canvas.Canvas):
    """Add page info to each page (page x of y)"""

    def __init__(self, *args, **kwargs):
        canvas.Canvas.__init__(self, *args, **kwargs)
        self._saved_page_states = []
        self._text = "Pag. %d di %d"

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_number(num_pages)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def draw_page_number(self, page_count):
        w, h = A4
        self.setFont("Helvetica", 9)
        self.drawCentredString(
            w / 2, 20 * mm, self._text % (self._pageNumber, page_count)
        )
