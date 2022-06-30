from pathlib import Path

import pytest

from exam2pdf import __version__
from exam2pdf.rlwrapper import get_std_aspect_image

from reportlab import platypus
from reportlab.lib.units import mm


class MockImageReader:
    def __init__(self, arg):
        pass

    @staticmethod
    def getSize():
        # width, height
        return 1, 1


def test_get_image_error(mocker):
    mocker.patch("reportlab.lib.utils.ImageReader", MockImageReader)
    mocker.patch("reportlab.platypus.Image")
    with pytest.raises(ValueError):
        get_std_aspect_image(Path("tests/sun.jpg"), size="hello world")


def test_get_image_x(mocker):
    mocker.patch("reportlab.lib.utils.ImageReader", MockImageReader)
    mocker.patch("reportlab.platypus.Image")
    get_std_aspect_image(Path("tests/sun.jpg"), size="x 0.5")
    platypus.Image.assert_called_once_with(
        "tests/sun.jpg", width=0.5, height=0.5
    )


def test_get_image_w(mocker):
    mocker.patch("reportlab.lib.utils.ImageReader", MockImageReader)
    mocker.patch("reportlab.platypus.Image")
    get_std_aspect_image(Path("tests/sun.jpg"), size="w 2")
    platypus.Image.assert_called_once_with("tests/sun.jpg", width=2 * mm, height=2 * mm)


def test_get_image_h(mocker):
    mocker.patch("reportlab.lib.utils.ImageReader", MockImageReader)
    mocker.patch("reportlab.platypus.Image")
    get_std_aspect_image(Path("tests/sun.jpg"), size="height3")
    platypus.Image.assert_called_once_with("tests/sun.jpg", width=3 * mm, height=3 * mm)
