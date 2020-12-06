from pathlib import Path

import exam2pdf as e2p


question_file = Path("questionario.pdf")

q1 = e2p.Question("question", "subject")
q1.answers = (e2p.Answer("reply a"),
          e2p.Answer("reply b"),
          e2p.Answer("reply c"))

q2 = e2p.Question("question", "subject")
q2.answers = (e2p.Answer("reply a"),
           e2p.Answer("reply b"),
          e2p.Answer("reply c"))

q3 = e2p.Question("question", "subject")
q3.answers = (e2p.Answer("reply a"),
          e2p.Answer("reply b"),
          e2p.Answer("reply c"))

exam = e2p.Exam(q1, q2, q3)

exam.print_exam(question_file, heading="ID Corso: ______________________")
