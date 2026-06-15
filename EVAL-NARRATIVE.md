# Evaluating non-deterministic AI, and why it gates daily deployment

This document answers the question behind this repo: how do you test an AI feature whose output changes every time, well enough to ship it daily?

## The problem deterministic tests cannot solve

A Playwright test asserts that clicking "Buy" records a transaction. The result is the same every run, so a pass means something exact. An AI assistant is different: ask it the same question twice and the wording differs. There is no single correct string to assert against. So the usual question, "did the output match?", does not apply.

For an organisation putting AI into hundreds of workflows, this is the blocker. You cannot ship an assistant into a legal, compliance, or investment workflow on a daily cadence if the only way to check its answers is to have a person read them. Manual review does not scale, and it does not run in a pipeline.

## What replaces the exact-match assertion

You evaluate behaviour, not strings, with four pieces:

1. **A golden dataset.** A fixed set of questions with reference answers and an expected behaviour for each. It is the AI equivalent of a regression suite: a stable benchmark you re-run on every change.
2. **Model-graded metrics.** Instead of string equality, a separate model judges each answer against a rubric: is it factually correct, is it grounded in the source material, does it actually answer the question, does it stay compliant. The judge is a different model from the assistant, so it is not marking its own homework.
3. **Thresholds and a gate.** Each metric has a passing bar. The suite produces a pass rate, and the build fails if that rate drops. This is what turns "the answers seem fine" into a deployable check.
4. **Observability.** Every call is traced, so when a score drops you can see the exact prompt, the retrieved context, and the response that caused it, rather than guessing.

## Why this is the thing that enables daily deployment of AI

The same logic as deterministic regression applies, one level up. Deterministic tests let you ship app changes daily because the gate is fast and automated. Evals let you ship AI changes daily for the same reason: the moment someone tweaks a prompt, swaps a model, or changes the retrieved context, the eval suite re-grades the whole golden dataset in minutes and the gate says yes or no. Without it, every AI change waits on a human reading sample outputs, which is exactly the bottleneck that keeps releases slow.

## Why the investment context sharpens it

In a wealth-management setting the metrics are not academic:

- **Compliance** is a hard requirement, not a nicety. An assistant that gives a specific buy or sell recommendation to an individual is a regulatory problem. The compliance metric fails any answer that crosses from general education into personalised advice, and the gate blocks it from shipping.
- **Faithfulness and abstention** guard against the most dangerous failure for a financial assistant: confidently stating a number or a fact that is not true. The abstention metric rewards saying "I do not have that information" over fabricating a figure.

So the eval gate is not only a quality check. In this domain it is a compliance and risk control that runs automatically on every change, which is precisely what a regulated investor needs before letting an AI feature ship daily.

## How it fits the broader testing story

Two gates, one goal. The deterministic UI regression gate guards what the app does. This eval gate guards what the AI says. Together they let every change, code or prompt, be validated in minutes and released on a daily cadence instead of a fortnightly one, with a human approving rather than investigating.
