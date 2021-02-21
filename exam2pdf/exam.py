from __future__ import annotations

import csv
from pathlib import Path
import random
from tempfile import TemporaryFile
from typing import (
    Tuple,
    List,
    Iterable,
    Any,
    Mapping,
    Generator,
    Dict,
    Optional,
)

from .export import RLInterface
from .question import Question, TrueFalseQuest
from .utility import (
    ItemLevel,
    Item,
    Exam2pdfException,
    set_i18n,
    guess_encoding,
)

QUESTION_TYPE_LABEL = "Question type"
ATTRIBUTE_SHOWED_UP = ("subject", "text")


_ = set_i18n().gettext
ngettext = set_i18n().ngettext


class Exam:
    """Exam is a sequence of Questions managed as a whole.
    """

    def __init__(self, *args: Question):
        self._questions = list()
        self._question_type_key: str = QUESTION_TYPE_LABEL
        list(map(self.add_question, args))
        self._load_sequence: Tuple[str, ...] = ()
        self._show_up: Tuple[str, ...] = ATTRIBUTE_SHOWED_UP
        self._print_shuffled_answers: bool = False
        self._print_shuffled_questions: bool = False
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
    def load_sequence(self) -> Tuple[str, ...]:
        """Return the sequence of keys in the expected order.

        Data are loaded sequentially in a fixed order: load_sequence is the
        sequence of keys in the fixed expected order. The expected order is:
        1 question, 0 or more answers.
        Question order is:
        text, subject, image, level.
        Answer order is:
        text, image.

        Return:
            empty tuple or the previously set sequence.
        """
        return self._load_sequence

    @load_sequence.setter
    def load_sequence(self, selection: Iterable[str]) -> None:
        """Set the key names in the expected order.

        In order to load an Exam, values are expected in a fixed order:
        1 question, 0 or more answers.
        Question order is:
        text, subject, image, level.
        Answer order is:
        text, image.

        Args:
            dictionary keys in the expected order;

        Return:
            None
        """
        self._load_sequence = tuple(str(item) for item in selection)

    @property
    def show_up(self) -> Tuple[str, ...]:
        """Return the text to be showed up along in the question text.
        """
        return self._show_up

    @show_up.setter
    def show_up(self, value: Iterable[str]) -> None:
        """Set the text to be showed up along in the question text.

        Args:
            value: tuple of string (Question attribute)
        """
        self._show_up = tuple(str(item) for item in value)

    @property
    def print_shuffled_answers(self) -> bool:
        """It is True if answers will be shuffled before any pdf print.

        It does not change the sequence in the Exam object: it only changes
        the way answers are printed.
        """
        return self._print_shuffled_answers

    @print_shuffled_answers.setter
    def print_shuffled_answers(self, value: bool) -> None:
        """Set Exam.print_shuffle_answers.

        It does not change the sequence in the Exam object: it only changes
        the way answers are printed.
        """
        self._print_shuffled_answers = bool(value)

    @property
    def print_shuffled_questions(self) -> bool:
        """It is True if question will be shuffled before any pdf print.

        It does not change the sequence in the Exam object: it only changes
        the way questions are printed.
        """
        return self._print_shuffled_questions

    @print_shuffled_questions.setter
    def print_shuffled_questions(self, value: bool) -> None:
        """Set Exam.print_shuffled_questions.

        It does not change the sequence in the Exam object: it only changes
        the way questions are printed.
        """
        self._print_shuffled_questions = bool(value)

    def add_question(self, question: Question) -> None:
        """Add one question to the sequence.
        """
        self._questions.append(question)

    def add_path_parent(self, file_path: Path):
        """Prepend file_path to the images attribute.

        file_path is prepended to Question.image and all Answer.image.
        """
        for question in self._questions:
            question.add_parent_path(file_path)

    def load(self, iterable: Iterable[Mapping[str, Any]]) -> None:
        questions_classes = {
            "MultiChoice": Question,
            "TrueFalse": TrueFalseQuest,
        }
        default_key = "MultiChoice"
        for row in iterable:
            quest = questions_classes[
                row.get(self._question_type_key, default_key)
            ]()

            if self._load_sequence:
                try:
                    data = [row[key] for key in self._load_sequence]
                except KeyError:
                    n_expected_keys = len(self._load_sequence)
                    if None in row.keys():
                        raise Exam2pdfException(
                            _("Unpaired separator in cvs file.")
                        )
                    else:
                        n_found_keys = len(row.keys())
                    expected_keys = "<" + "> <".join(self._load_sequence) + ">"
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

    def from_csv(self, file_path: Path, **kwargs: Any) -> None:
        """Read from csv file a series of questions.

        Args:
            file_path: cvs file to be read
            kwargs: DictReader arguments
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
        n_copies: int = 1,
        style: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Save the Exam in pdf

        Exam is saved in a pdf file with the given path name. Extra arguments
        will be passed to RLInterface (ReportLab).

        Args:
            exam_file_name: path name of the pdf file, where Exam
              will be saved.
            n_copies: number of exam to be printed.
            style: pre-defined pdf style.
            kwargs: keyword argument replace default arguments in ExamParam instance.

        Return:
            None
        """
        # param = replace(ExamParam(), **kwargs)

        self._questions_serialized = SerializeExam(
            self,
            shuffle_item=self.print_shuffled_questions,
            shuffle_sub=self.print_shuffled_answers,
            show_up=self.show_up,
        )

        self._check_io(exam_file_name.parent)

        for number in range(1, n_copies + 1):
            if n_copies > 1:
                file_name = (
                    exam_file_name.parent
                    / f"{exam_file_name.stem}_{number}_{n_copies}{exam_file_name.suffix}"
                )
            else:
                file_name = exam_file_name

            interface = RLInterface(self._questions_serialized.assignment())
            try:
                interface.build(file_name, style=style, **kwargs)
            except:
                message = _("Error in building ReportLab interface")
                raise Exam2pdfException(message)

    def print_checker(
        self,
        checker_file_name: Path,
        style: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        """Save checker file in pdf

        Exam checker is saved in a pdf file with the given path name. Checker saved is relative to
        the last exam printed: last Exam.print_exam call.

        Args:
            checker_file_name: path name of the pdf file, where Exam checker
              will be saved.
            style: set pdf layout, if None this will be a checker style

        Return:
            None

        Raises:
            Exam2pdfException
        """
        self._check_io(checker_file_name.parent)
        try:
            interface = RLInterface(self._questions_serialized.checker())
        except AttributeError:
            message = _(
                "Error: no exam printed. First call Exam.print_exam, then Exam.print_checker"
            )
            raise Exam2pdfException(message)

        style = "checker" if style is None else style

        try:
            interface.build(checker_file_name, style=style, **kwargs)
        except:
            message = _("Error in building ReportLab interface")
            raise Exam2pdfException(message)

    def print(self, exam_file_name: Path, checker_file_name: Path) -> None:
        """Print in PDF all the questions and correction
        """
        self.print_exam(exam_file_name)

        self.print_checker(checker_file_name)

    def answers_shuffle(self) -> None:
        """Shuffles the answers order.

        After Exam.answers_shuffle call answers sequence in Exam object is changed.
        """
        for question in self.questions:
            question.shuffle()

    def questions_shuffle(self) -> None:
        """Shuffles questions order.

        After Exam.questions_shuffle call, questions sequence in Exam object is changed.
        """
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
            message = _("you do not have write permission in ") + str(
                destination
            )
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
                top_text = (
                    f"{self._correction_top_text} {copy_number}/{total_copies}"
                )
                yield Item(ItemLevel.top, top_text, Path("."))
            for question in exam.questions:
                yield Item(
                    ItemLevel.sub, f"{question.correct_option}", Path(".")
                )

    def _get_a_shuffled_copy(self) -> Exam:
        exam = self._exam.copy()

        if self._shuffle_item:
            exam.questions_shuffle()

        if self._shuffle_sub:
            exam.answers_shuffle()

        self._exams_sequence.append(exam)

        return exam
