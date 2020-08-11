from __future__ import annotations

import csv
from pathlib import Path
import random
from tempfile import TemporaryFile
from typing import Tuple, List, Iterable, Any, Mapping, Generator, Dict, Optional

from .export import RLInterface
from .question import Question, TrueFalseQuest
from .utility import ItemLevel, Item, Exam2pdfException, set_i18n, guess_encoding


_ = set_i18n().gettext
ngettext = set_i18n().ngettext


class Exam:
    """Exam is a sequence of Questions managed as a whole.
    """

    def __init__(self, *args: Question):
        self._questions = list()
        self._question_type_key: str = "Question type"
        list(map(self.add_question, args))
        self._attribute_selector: Tuple[str, ...] = ()
        self._questions_serialized: Optional[SerializeExam] = None

    @property
    def questions(self) -> Tuple[Question, ...]:
        return tuple(self._questions)

    @questions.setter
    def questions(self, values: Iterable[Question]) -> None:
        """Set questions given a sequence of them, overriding any
        previous data.
        """
        # Reset
        self._questions = []

        list(map(self.add_question, values))

    @property
    def attribute_selector(self) -> Tuple[str, ...]:
        return self._attribute_selector

    @attribute_selector.setter
    def attribute_selector(self, selection: Iterable[str]) -> None:
        self._attribute_selector = tuple(str(item) for item in selection)

    def add_question(self, question: Question) -> None:
        """Add one question to the sequence.
        """
        self._questions.append(question)

    def add_path_parent(self, file_path: Path):
        for question in self._questions:
            question.add_parent_path(file_path)

    def load(self, iterable: Iterable[Mapping[str, Any]]) -> None:
        questions_classes = {"MultiChoice": Question, "TrueFalse": TrueFalseQuest}
        default_key = "MultiChoice"
        for row in iterable:
            quest = questions_classes[row.get(self._question_type_key, default_key)]()
            if self._attribute_selector:
                try:
                    data = [row[key] for key in self._attribute_selector]
                except KeyError:
                    n_expected_keys = len(self._attribute_selector)
                    if None in row.keys():
                        raise Exam2pdfException(_("Unpaired separator in cvs file."))
                    else:
                        n_found_keys = len(row.keys())
                    expected_keys = "<" + "> <".join(self._attribute_selector) + ">"
                    found_keys = "<" + "> <".join(row.keys()) + ">"
                    message1 = ngettext(
                        "Expected heading field in csv file is ",
                        "Expected heading fields in csv file are ",
                        n_expected_keys,
                    )
                    message2 = ngettext(
                        ". Heading field Found instead is ",
                        ". Heading fields found, instead, are ",
                        n_found_keys,
                    )
                    raise Exam2pdfException(
                        message1.format(n_expected_keys)
                        + expected_keys
                        + message2.format(n_found_keys)
                        + found_keys
                    )
            else:
                data = [row[key] for key in row]
            if data:
                self.add_question(quest)
                iterator = iter(data)
                quest.load_sequentially(iterator)

    def from_csv(self, file_path: Path, **kwargs: Any):
        """Read from csv file a series of questions.
        """
        encoding = guess_encoding(file_path)

        with file_path.open(encoding=encoding) as csv_file:
            reader = csv.DictReader(csv_file, **kwargs)
            rows: List[Dict[str, str]] = [row for row in reader]

        self.load(rows)
        self.add_path_parent(file_path)

    def copy(self) -> Exam:
        questions = (question.copy() for question in self.questions)
        new_exam = Exam(*questions)
        return new_exam

    def print_exam(
        self,
        exam_file_name: Path,
        shuffle_answers: bool = True,
        shuffle_questions: bool = False,
        show_up: Tuple[str, ...] = ("subject", "text"),
        heading: str = "",
        footer: str = str,
        n_copies: int = 1,
        bullet_type: Tuple[str, str] = ("1", "A"),
        **kwargs,
    ) -> None:
        """Save the Exam in pdf

        Exam is saved in a pdf file with the given path name. Extra arguments
        will be passed to RLInterface (ReportLab).

        Args:
            exam_file_name: path name of the pdf file, where Exam
              will be saved.
            shuffle_answers: if True, answers in pdf file will be shuffled.
            shuffle_questions: if True, questions in pdf file will be shuffled.
            show_up: set which field will be showed up in the questions.
            heading: text used as heading in pdf file; if not set, file name will be used as heading.
              If more then one copy is saved, a copy identifier is appended to the heading.
            footer: text used as footer in pdf file.
            n_copies: number of pdf files saved; if applicable, shuffled will be done per file.
              If more then one copy is requested, a copy identifier will be appended to file name.
            bullet_type: set the top item and sub item bullet type (two items are expected).

        Return:
            None

        """
        self._questions_serialized = SerializeExam(
            self, shuffle_answers, shuffle_questions, show_up
        )

        self._check_io(exam_file_name.parent)

        heading = exam_file_name.name if heading == "" else heading

        for number in range(1, n_copies + 1):
            if n_copies > 1:
                file_name = (
                    exam_file_name.parent
                    / f"{exam_file_name.stem}_{number}_{n_copies}{exam_file_name.suffix}"
                )
                heading = f"{heading} {number}/{n_copies}"
            else:
                file_name = exam_file_name

            interface = RLInterface(
                self._questions_serialized.assignment(),
                file_name,
                heading,
                footer,
                bullet_type[0],
                bullet_type[1],
                **kwargs,
            )
            try:
                interface.build()
            except:
                message = _("Error in building ReportLab interface")
                raise Exam2pdfException(message)

    def print_checker(
        self,
        checker_file_name: Path,
        heading: str = "",
        footer: str = "",
        bullet_type: Tuple[str, str] = ("A", "1"),
    ) -> None:
        """Save checker file in pdf

        Exam checker is saved in a pdf file with the given path name. Checker saved is relative to
        the last exam printed: last Exam.print_exam call.

        Args:
            checker_file_name: path name of the pdf file, where Exam checker
              will be saved.
            heading: text used as heading in pdf file.
            footer: text used as footer in pdf file.
            bullet_type: set the top item and sub item bullet type (two items are expected).

        Return:
            None

        Raises:
            Exam2pdfException
        """
        self._check_io(checker_file_name.parent)
        try:
            interface = RLInterface(
                self._questions_serialized.checker(),
                checker_file_name,
                heading,
                footer,
                bullet_type[0],
                bullet_type[1],
            )
        except AttributeError:
            message = _(
                "Error: no exam printed. First call Exam.print_exam, then Exam.print_checker"
            )
            raise Exam2pdfException(message)

        try:
            interface.build()
        except:
            message = _("Error in building ReportLab interface")
            raise Exam2pdfException(message)

    def print(self, exam_file_name: Path, checker_file_name: Path) -> None:
        """Print in PDF all the questions and correction
        """
        self.print_exam(exam_file_name)

        self.print_checker(checker_file_name)

    def answers_shuffle(self):
        for question in self.questions:
            question.shuffle()

    def questions_shuffle(self):
        random.shuffle(self._questions)

    def _check_io(self, destination: Path) -> None:
        # TODO if called by print_checker, images are not to be checked
        """Check I/O permission and images.

        Check for write permission and exam images availability.

        Args:
            destination: folder which permission has to be checked

        Return:
            None

        Raises:
            Exam2pdfException if user have no write permission in the given folder
            Exam2pdfException if not all the exam images are found
        """
        try:
            with TemporaryFile(dir=str(destination)) as fp:
                fp.write(b"")
        except PermissionError:
            message = _("you do not have write permission in ") + str(destination)
            raise Exam2pdfException(message)

        for question in self._questions:
            image: Path = question.image
            if image != Path() and not image.is_file():
                message = _("image file not found: ") + str(image)
                raise Exam2pdfException(message)
            for answer in question.answers:
                image = answer.image
                if image != Path() and not image.is_file():
                    message = _("image file not found: ") + str(image)
                    raise Exam2pdfException(message)

    def __str__(self) -> str:
        output: List[str] = []
        for question in self._questions:
            output.append(question.__str__())
        return "".join(output)


class SerializeExam:
    """Serialize questions, made of text and image, and
    answers, made of text and image.
    """

    def __init__(
        self,
        exam: Exam,
        shuffle_item: bool = False,
        shuffle_sub: bool = False,
        show_up: Tuple[str, ...] = ("text",),
    ):
        self._exam: Exam = exam
        self._shuffle_item: bool = shuffle_item
        self._shuffle_sub: bool = shuffle_sub
        self._exams_sequence: List[Exam] = []
        self._correction_top_text: str = _("checker")
        self._show_up: Tuple[str, ...] = show_up

    def assignment(self) -> Generator[Item, None, None]:
        exam = self._get_a_shuffled_copy()
        for question in exam.questions:
            text_shown = [
                str(getattr(question, name, ""))
                for name in self._show_up
                if str(getattr(question, name, "")) != ""
            ]
            yield Item(ItemLevel.top, " - ".join(text_shown), question.image)
            for answer in question.answers:
                yield Item(ItemLevel.sub, answer.text, answer.image)

    def checker(self) -> Generator[Item, None, None]:
        total_copies = len(self._exams_sequence)
        for copy_number, exam in enumerate(self._exams_sequence, 1):
            if exam.questions != ():
                top_text = f"{self._correction_top_text} {copy_number}/{total_copies}"
                yield Item(ItemLevel.top, top_text, Path("."))
            for question in exam.questions:
                yield Item(ItemLevel.sub, f"{question.correct_option}", Path("."))

    def _get_a_shuffled_copy(self) -> Exam:
        exam = self._exam.copy()

        if self._shuffle_item:
            exam.questions_shuffle()

        if self._shuffle_sub:
            exam.answers_shuffle()

        self._exams_sequence.append(exam)

        return exam
