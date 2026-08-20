# ============================================================
# MOCK INTERVIEW AGENT
#
# Conducts a multi-turn interactive interview: one question at
# a time, evaluates the student's answer against the STAR method
# (Situation, Task, Action, Result) for behavioral questions or
# technical correctness for technical questions, then moves on.
#
# State lives in the Chainlit session (see app.py), not inside
# this class, so this agent is a stateless question/evaluation
# generator that the caller drives turn by turn.
# ============================================================

from dotenv import load_dotenv
from utils.llm_config import get_llm
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from utils.llm_retry import invoke_with_retry

load_dotenv()


class MockInterviewAgent:

    def __init__(self):
        self.llm = get_llm(temperature=0.4, timeout=30, max_retries=2)

        self.question_prompt = ChatPromptTemplate.from_template(
            """
You are conducting a live mock interview for a candidate targeting
the role of {role}. Their known skills: {skills}.

Questions asked so far (do not repeat these or close variants):
{asked_questions}

Question number {question_number} of {total_questions}.

Ask exactly ONE interview question now. Alternate between technical
and behavioral questions across the interview: use behavioral
questions (suited to STAR-method answers) on odd question numbers,
and role-specific technical questions on even question numbers.

Return ONLY the question text, nothing else. No preamble, no
numbering, no explanation.
"""
        )

        self.eval_prompt = ChatPromptTemplate.from_template(
            """
You are an interview coach evaluating one answer in a live mock
interview for a candidate targeting {role}.

Question asked:
{question}

Candidate's answer:
{answer}

If this was a behavioral question, evaluate the answer against the
STAR method (Situation, Task, Action, Result) - note which parts
were present and which were missing or weak.

If this was a technical question, evaluate correctness, clarity,
and depth of the answer relative to what a {role} candidate should
know.

Give a score from 1 to 10.

OUTPUT FORMAT:

**Score:** X/10

**Feedback:** 2-4 sentences, specific and actionable. Point out
what was strong and what to improve. Be encouraging but honest.
Do not invent details the candidate didn't say.
"""
        )

        self.summary_prompt = ChatPromptTemplate.from_template(
            """
You are an interview coach. The candidate targeting {role} just
completed a {total_questions}-question mock interview.

Per-question scores and feedback:
{transcript}

Write a short overall summary:

## Mock Interview Summary

**Average Score:** X/10

**Overall Impression:** 2-3 sentences.

**Top Strengths:** bullet list, 2-3 items.

**Priority Improvements:** bullet list, 2-3 items, most important first.

**Recommendation:** one sentence on interview readiness.
"""
        )

        self.question_chain = self.question_prompt | self.llm | StrOutputParser()
        self.eval_chain = self.eval_prompt | self.llm | StrOutputParser()
        self.summary_chain = self.summary_prompt | self.llm | StrOutputParser()

    def next_question(self, role, skills, asked_questions, question_number, total_questions):
        return invoke_with_retry(
            self.question_chain,
            {
                "role": role,
                "skills": skills,
                "asked_questions": "\n".join(asked_questions) or "(none yet)",
                "question_number": question_number,
                "total_questions": total_questions,
            }
        )

    def evaluate_answer(self, role, question, answer):
        return invoke_with_retry(
            self.eval_chain,
            {"role": role, "question": question, "answer": answer}
        )

    def summarize(self, role, total_questions, transcript_text):
        return invoke_with_retry(
            self.summary_chain,
            {
                "role": role,
                "total_questions": total_questions,
                "transcript": transcript_text,
            }
        )
