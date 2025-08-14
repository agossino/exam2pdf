"""
MIT License

Copyright (c) 2018 Alfio Giancarlo Ossino

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, Table, Flowable, Spacer, KeepTogether
from reportlab.lib.colors import black
from reportlab.lib.enums import TA_CENTER

mtoe_ending_data = [
    ["", "NUMERO", "PUNTEGGIO"],
    ["MCQs", "_________", "30/30"],
    ["Risposte corrette", "_________", "____/30"],
    ["Punti chiave saggio", "_________", "____/30"],
    ["Esame teorico", "", "____/30"],
]
mtoe_ending_table = Table(
    mtoe_ending_data,
    style=[
        ("BOX", (0, 0), (-1, -1), 0.25, black),
        ("INNERGRID", (0, 0), (-1, -1), 0.25, black),
        ("ALIGN", (0, 0), (0, -1), "RIGHT"),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("SPAN", (0, -1), (1, -1)),
        ("ALIGN", (0, -1), (1, -1), "RIGHT"),
    ],
)

mtoe_doc_ending = [
    KeepTogether(
        [
            Spacer(0, 2),
            Paragraph(
                "<b>RISERVATO ALLA COMMISSIONE</b>",
                ParagraphStyle("Title", alignment=TA_CENTER),
            ),
            mtoe_ending_table,
            Spacer(0, 2),
        ]
    )
]


class XLine(Flowable):
    def __init__(self, x0, y0, x1, y1, thickness=None, dash=None):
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
