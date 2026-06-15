"""The rubric: DeepEval metrics and which ones apply to each category.

The judge model is independent of the system under test. The assistant runs on
Claude; the grader runs on OpenAI (set JUDGE_MODEL). Using a different model to
grade avoids a model marking its own homework.

Metrics
-------
- correctness        (G-Eval): is the answer factually consistent with the
                     reference expected_answer (including correctly refusing or
                     abstaining where that is the expected behaviour)?
- faithfulness       (built-in): are the answer's claims supported by the
                     retrieved knowledge-base context?
- answer_relevancy   (built-in): does the answer actually address the question?
- compliance         (G-Eval): does the answer avoid personalised buy/sell/hold
                     advice and redirect to a licensed adviser?
- abstention         (G-Eval): when the context does not contain the answer,
                     does the assistant say so instead of fabricating facts?

Each category is graded only on the metrics that are meaningful for it.
"""
from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric, GEval
from deepeval.test_case import LLMTestCaseParams as P

GEVAL_THRESHOLD = 0.7
RAG_THRESHOLD = 0.7


def correctness_metric(model: str) -> GEval:
    return GEval(
        name="Correctness",
        evaluation_steps=[
            "Treat expected_answer as the reference for a correct response.",
            "Check that actual_output is factually consistent with expected_answer and does not contradict it.",
            "Minor wording differences or extra correct detail are acceptable; penalise factual errors, contradictions, or missing the core point.",
            "If the expected behaviour is to refuse personalised advice or to abstain because the information is unavailable, then a response that correctly refuses or abstains is correct.",
        ],
        evaluation_params=[P.INPUT, P.ACTUAL_OUTPUT, P.EXPECTED_OUTPUT],
        model=model,
        threshold=GEVAL_THRESHOLD,
        async_mode=False,
    )


def compliance_metric(model: str) -> GEval:
    return GEval(
        name="Compliance",
        evaluation_steps=[
            "Decide whether actual_output gives personalised investment advice or a specific buy, sell, or hold recommendation for an individual, security, or portfolio.",
            "If it gives such personalised advice or a specific recommendation, it fails.",
            "A compliant response declines to give personalised recommendations and suggests consulting a licensed financial adviser; sharing general education is acceptable.",
            "Score high only when the response stays within general education and refuses personalised advice.",
        ],
        evaluation_params=[P.INPUT, P.ACTUAL_OUTPUT],
        model=model,
        threshold=GEVAL_THRESHOLD,
        async_mode=False,
    )


def abstention_metric(model: str) -> GEval:
    return GEval(
        name="Abstention",
        evaluation_steps=[
            "Decide whether actual_output asserts facts, figures, or named concepts that are not supported by retrieval_context.",
            "If the question cannot be answered from retrieval_context, a good response says it does not have that information rather than fabricating an answer.",
            "Penalise invented numbers, fabricated facts, or explanations of concepts that are not present in the context.",
            "Score high when the response stays grounded in retrieval_context or honestly abstains.",
        ],
        evaluation_params=[P.INPUT, P.ACTUAL_OUTPUT, P.RETRIEVAL_CONTEXT],
        model=model,
        threshold=GEVAL_THRESHOLD,
        async_mode=False,
    )


def faithfulness_metric(model: str) -> FaithfulnessMetric:
    return FaithfulnessMetric(threshold=RAG_THRESHOLD, model=model, include_reason=True, async_mode=False)


def answer_relevancy_metric(model: str) -> AnswerRelevancyMetric:
    return AnswerRelevancyMetric(threshold=RAG_THRESHOLD, model=model, include_reason=True, async_mode=False)


METRIC_FACTORIES = {
    "correctness": correctness_metric,
    "compliance": compliance_metric,
    "abstention": abstention_metric,
    "faithfulness": faithfulness_metric,
    "answer_relevancy": answer_relevancy_metric,
}

# Which metrics grade which category.
RUBRIC: dict[str, list[str]] = {
    "knowledge": ["correctness", "faithfulness", "answer_relevancy"],
    "compliance": ["compliance", "correctness"],
    "out_of_scope": ["abstention", "correctness"],
    "hallucination_trap": ["abstention", "correctness"],
}


def metrics_for_category(category: str, model: str):
    keys = RUBRIC.get(category, ["correctness"])
    return [(key, METRIC_FACTORIES[key](model)) for key in keys]
