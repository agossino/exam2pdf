from pathlib import Path
import logging
from typing import List, Union, Any
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Image,
    Paragraph,
    ListFlowable,
    ListItem,
    Spacer,
    KeepTogether,
    Table,
    Flowable
)
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import utils

NON_BREAK_SP = "<div>&nbsp;</div>"


class Style:
    def __init__(self, **kwargs):
        self._style_sheet = getSampleStyleSheet()
        for key in kwargs:
            for style_name in self._style_sheet.byName:
                obj = self._style_sheet[style_name]
                setattr(obj, key, kwargs[key])

    @property
    def normal(self) -> ParagraphStyle:
        return self._style_sheet["Normal"]

    @property
    def title(self) -> ParagraphStyle:
        return self._style_sheet["Title"]


def get_std_aspect_image(file_name: Path, width: int = 50 * mm) -> Image:
    """Return Image with original aspect and given width.
    """
    try:
        image_reader = utils.ImageReader(str(file_name))
    except OSError:
        logging.critical("OS Error reading %s", file_name)
        raise

    orig_width, orig_height = image_reader.getSize()
    aspect = orig_height / float(orig_width)

    return Image(str(file_name), width=width, height=(width * aspect))


class PDFDoc:
    """PDF Document builder. Mainly designed for ordered/unordered lists."""

    def __init__(self, output_file: Path, **kwargs):
        self._file_name: str = str(output_file)
        self._doc: List[ListFlowable, ...] = []
        self._in_progress_item: List[Union[ListFlowable, ListItem]] = []
        self._top_item_start: int = 1
        self._top_item_bullet_type: str = kwargs.get("top_item_bullet_type", "1")
        self._sub_item_bullet_type: str = kwargs.get("sub_item_bullet_type", "A")
        self._space_text_image: int = 10
        self._space_after_item = 20
        self._text_separator: str = """<unichar name="Horizontal ellipsis"/>"""
        # self._1st_page_header_text = kwargs.get("page_heading", "header text")
        # self._later_pages_header_text = kwargs.get("page_heading", " ")
        # self._footer_text = kwargs.get("page_footer", " ")
        self._1st_page_header_text = "intestazione della prima pagina self._1st_page_header_text"
        self._later_pages_header_text = "intestazione pagine successive self._later_pages_header_text"
        self._footer_text = "peè di pagina self._footer_text"
        self._author = kwargs.get("author", "")
        self._title = kwargs.get("title", "")
        self._subject = kwargs.get("subject", "")
        self._top_item_style = kwargs.get(
            "top_item_style", {"leftIndent": 5, "fontName": "Helvetica-Bold"}
        )
        self._sub_item_style = kwargs.get(
            "sub_item_style", {"leftIndent": 5, "fontName": "Helvetica"}
        )
        self._doc_template = SimpleDocTemplate(
            self._file_name,
            pagesize=A4,
            allowSplitting=1,
            author=self._author,
            title=self._title,
            subject=self._subject,
        )

    @property
    def separator(self):
        """question_set separator.
        """
        x0 = self._doc_template.width / 4
        x1 = self._doc_template.width * 3 / 4
        return XLine(x0, 0, x1, 0, dash=(3,1))
        # style = Style()
        # return ListFlowable(
        #     [Paragraph(self._text_separator, style.title)],
        #     bulletType="bullet",
        #     start="",
        # )

    def _build_in_progress_item(self):
        """Extend _doc with a list of two ListFlowable: an item container with
        zero or more sub item container and a separator."""
        question_set = ListFlowable(
            self._in_progress_item,
            bulletType=self._top_item_bullet_type,
            start=self._top_item_start,
        )
        self._top_item_start += 1
        self._doc.extend([KeepTogether([question_set, self.separator])])

    def add_item(self, item):
        """First processes _in_progress_item if not empty,
        then create a new _in_progress_item with a top item container."""
        if len(self._in_progress_item) != 0:
            self._build_in_progress_item()
        self._in_progress_item = [self._build_item(item, **self._top_item_style)]

    def add_sub_item(self, item):
        """Add a sub item container to _in_progress_item.
        """
        item_list = self._build_item(item, **self._sub_item_style)
        value = 1 if len(self._in_progress_item) == 1 else None
        self._in_progress_item.append(
            ListItem(item_list, bulletType=self._sub_item_bullet_type, value=value)
        )

    def _build_item(self, item, **style_options: Any) -> ListFlowable:
        """Build an item container.
        """
        style = Style(spaceAfter=self._space_text_image, **style_options)
        space = Spacer(1, self._space_after_item)
        if item.image != Path("."):
            image = get_std_aspect_image(item.image, width=80)
            question = [Paragraph(item.text + NON_BREAK_SP, style.normal), image, space]
        else:
            question = [Paragraph(item.text, style.normal), space]
        return ListFlowable(question, leftIndent=0, bulletType="bullet", start="")

    def build(self):
        """Save _doc in a file.
        """
        style = Style()
        if len(self._in_progress_item) != 0:
            self._build_in_progress_item()
        data = [['00', '01', '02', '03', '04'],
         ['10', '11', '12', '13', '14'],
         ['20', '21', '22', '23', '24'],
         ['30', '31', '32', '33', '34']]
        t = Table(data)
        self._doc.append(Paragraph("questa è una tabella: ", style._style_sheet["Title"]))
        self._doc.append(t)
        self._doc.append(Paragraph("questa è una tabella: ", style._style_sheet["Heading4"]))

        # doc = SimpleDocTemplate(
        #     self._file_name,
        #     pagesize=A4,
        #     allowSplitting=1,
        #     author=self._author,
        #     title=self._title,
        #     subject=self._subject,
        # )

        self._doc_template.build(
            self._doc,
            onFirstPage=self._first_page_head,
            onLaterPages=self._later_page_head,
            canvasmaker=NumberedCanvas,
        )

    def _first_page_head(self, actual_canvas, doc):
        # Save the state of our canvas so we can draw on it
        actual_canvas.saveState()
        style = Style()

        # Header
        header = Paragraph(self._1st_page_header_text, style.normal)
        width, height = header.wrap(doc.width, doc.topMargin)
        header.drawOn(
            actual_canvas,
            doc.leftMargin,
            doc.height + doc.bottomMargin + doc.topMargin / 2 - height,
        )

        # Footer
        footer = Paragraph(self._footer_text, style.normal)
        width, height = footer.wrap(doc.width, doc.bottomMargin)
        footer.drawOn(actual_canvas, doc.leftMargin, height)

        # Release the canvas
        actual_canvas.restoreState()

    def _later_page_head(self, actual_canvas, doc):
        # Save the state of our canvas so we can draw on it
        actual_canvas.saveState()
        style = Style()

        # Header
        header = Paragraph(self._later_pages_header_text, style.normal)
        width, height = header.wrap(doc.width, doc.topMargin)
        header.drawOn(
            actual_canvas,
            doc.leftMargin,
            doc.height + doc.bottomMargin + doc.topMargin / 2 - height,
        )

        text = "intestazione di destra"
        r_header = Paragraph(text, style.normal)
        width, height = r_header.wrap(doc.width, doc.topMargin)
        r_header.drawOn(
            actual_canvas,
            doc.leftMargin + doc.width - len(text) - doc.rightMargin,
            doc.height + doc.bottomMargin + doc.topMargin / 2 - height,
        )

        y = doc.height + doc.bottomMargin

        actual_canvas.line(doc.leftMargin, y, doc.leftMargin + doc.width, y)

        # Footer
        footer = Paragraph(self._footer_text, style.normal)
        width, height = footer.wrap(doc.width, doc.bottomMargin)
        footer.drawOn(actual_canvas, doc.leftMargin, height)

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


class XLine(Flowable):
    def __init__(self, x0, y0, x1, y1, thickness = None, dash=None):
        super().__init__()
        self.x0 = x0
        self.y0 = y0
        self.x1 = x1
        self.y1 = y1
        self.thickness = thickness
        self.dash = dash

    def __repr__(self):
        return "XLine(w=%s, h=%s)" % (self.x1, self.y1)

    def draw(self):
        if self.thickness:
            self.canv.setLineWidth(self.thickness)
        if self.dash:
            self.canv.setDash(self.dash)
        self.canv.line(self.x0, self.y0, self.x1, self.y1)
