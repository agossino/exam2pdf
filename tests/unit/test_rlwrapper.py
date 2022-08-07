from pathlib import Path

import pytest

import exam2pdf.rlwrapper
from exam2pdf.rlwrapper import get_std_aspect_image


def test_get_image_error(mocker):
    """Argument size invalid."""
    # Arrange
    # Mock where it is used, and not where it’s defined (source)
    mocker.patch(
        "exam2pdf.rlwrapper.get_image_size", return_value=(1, 1)
    )  # my function is mocked
    mocker.patch(
        "exam2pdf.rlwrapper.platypus.Image"
    )  # library is mocked, Don’t Mock What You Don’t Own

    # Act, Assert
    with pytest.raises(ValueError):
        get_std_aspect_image(Path("any file"), size="hello world")


def test_get_image_x1(mocker):
    """Test half size image."""
    # Arrange
    # Mock where it is used, and not where it’s defined (source)
    # In both cases I mocked my functions
    mocker.patch("exam2pdf.rlwrapper.get_image_size", return_value=(1, 1))
    mocked_get_RL_image = mocker.patch.object(
        exam2pdf.rlwrapper, "get_RL_image"
    )

    # Act
    get_std_aspect_image(Path("any file"), size="x 1")

    # Assert
    mocked_get_RL_image.assert_called_once_with(
        Path("any file"), width=1, height=1
    )


def test_get_image_x05(mocker):
    """Test half size image."""
    # Arrange

    # Mock where it is used, and not where it’s defined (source)
    # This time, as exercise see Stackoverflow 3 July my question, library is mocked,
    mock_image_reader = mocker.patch(
        "exam2pdf.rlwrapper.utils.ImageReader", spec_set=True
    )
    mock_image_reader.return_value.getSize.return_value = 1, 1

    mocker.patch("exam2pdf.rlwrapper.platypus.Image")

    # Act
    get_std_aspect_image(Path("aabbcc"), size="x 0.5")

    # Assert
    exam2pdf.rlwrapper.platypus.Image.assert_called_once_with(
        Path("aabbcc"), width=0.5, height=0.5
    )


def test_get_image_w(mocker):
    """Test width 2: 2 * 0.5 mm = 1"""
    mocker.patch("exam2pdf.rlwrapper.get_image_size", return_value=(1, 1))
    mocked = mocker.patch.object(exam2pdf.rlwrapper, "get_RL_image")
    mocker.patch.object(exam2pdf.rlwrapper, "mm", 0.5)
    get_std_aspect_image(Path("any file"), size="w 2")
    mocked.assert_called_once_with(Path("any file"), width=1, height=1)


def test_get_image_h(mocker):
    """ "Test height 3: 3 * 0.5 mm = 1.5"""
    mocker.patch("exam2pdf.rlwrapper.get_image_size", return_value=(1, 1))
    mocked = mocker.patch.object(exam2pdf.rlwrapper, "get_RL_image")
    mocker.patch.object(exam2pdf.rlwrapper, "mm", 0.5)
    get_std_aspect_image(Path("any file"), size="height3")
    mocked.assert_called_once_with(Path("any file"), width=1.5, height=1.5)
