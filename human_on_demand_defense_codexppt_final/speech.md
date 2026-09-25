# Presenter Notes

## Slide 1: Can Disagreement Help Humans Find T2I Judge Errors?

Good afternoon, professor. My name is Zhengyi Zhao. Today I will present my plan for the independent project.

I am not building a new image generator, and I am not proposing a new general image score. My question is very focused: when AI judges score text-to-image results, they sometimes make the same mistake. If I can ask a person to check only a small part of the data, which images should I send?

The practical goal is to spend limited human time on the images most likely to reveal a problem with the automatic judges.

## Slide 2: Why Judge Agreement Is Not Enough

Let me start with the problem. Suppose a prompt asks for two red birds on a blue bench, but the image shows only one bird. Two whole-image judges may both give a high score because the image looks generally correct. They agree with each other, but they are both wrong.

A simple disagreement strategy would not select this image for human review, because the judges agree. Agreement tells us that the judges behave similarly, but it does not tell us that they are correct.

GenEval 2 and related work already provide condition-level checks, such as asking whether there are two birds. I will reuse this existing type of check as an audit signal. The question is whether the difference between the whole-image score and the condition check helps choose images for human review under a fixed budget. This difference is only a warning sign, not proof of an error. The human check is still the final reference.

## Slide 3: What Does This Study Test?

The study has three simple goals.

First, I will find out whether two judges can agree and still make the same mistake. Second, I will compare different ways to choose images for human review, using the same human budget. Third, I will check whether the same rule still works on images from a new generator.

The main result is not a new score. It is a clear test of which review signal finds more real judge errors. This keeps the project small enough to run in two months while still producing a measurable answer.

## Slide 4: What Previous Studies Do Not Check

I want to be clear about what is already done and what I am adding.

Several parts of this project have strong prior work. Active testing studies how to choose a small number of examples. TIFA, DSG, Gecko, and EvalMuse study detailed checks of image conditions. Other work studies judge reliability and the use of limited human labels.

GenEval 2 is especially close. It already uses visual conditions, human checks, and Soft-TIFA to combine them. I do not claim those ideas as new.

My narrower question is different: can these existing signals help choose which examples a person should inspect under a fixed budget, especially when two judges agree? The contribution is about finding errors efficiently, not about creating a new atomic score.

I will not claim that condition checks replace human judgment or produce a perfect ranking. I will only test whether they help a person find more errors with the same review budget.

## Slide 5: How We Find Hidden Mistakes

This slide shows the pipeline.

Step one: two fixed image judges give whole-image scores. Step two: I reuse simple condition questions from the prompt, such as “Are there two birds?” Step three: I choose the top ten percent of images where the two checks differ.

Then, and only then, do I show the human scores. This keeps the test fair: the selection method cannot look at the answer in advance.

## Slide 6: How We Measure a Mistake

I use three simple quantities.

Mistake size means how far a judge score is from the person’s score. Judge difference means how far apart the two judge scores are. Check difference means how different the whole-image score and the condition check are.

The key case is the shared mistake: the judges are close to each other, but both are wrong. This is exactly the kind of error that disagreement alone may miss.

## Slide 7: Data and Human Checking Budget

For data, I will start with EvalMuse. If needed, I will use compatible data from Gecko or GenAI-Bench.

The main human-review budget is ten percent of the test pool. Five and twenty percent are comparison settings. I will keep similar prompts together when splitting the data, and I will show human scores only after choosing the images.

I will mainly reuse public human ratings and personally review only about fifty to one hundred examples. This keeps the workload feasible.

## Slide 8: Methods We Compare

I will compare three groups.

The basic choices are random selection and judge disagreement. The extra checks ask condition questions and use the difference between the two checks. Finally, I will make the comparison fair by using the same human budget and about the same computer time.

The main method combines judge disagreement with the existing condition check. The question is whether this combination finds errors that disagreement alone misses.

If it does not improve the result after computer time is matched, I will treat that as evidence against using the extra check. A negative result is still a useful result.

## Slide 9: How We Know If It Works

This slide summarizes the four experiments.

E1 asks: when do agreeing judges fail? E2 is the main budget experiment: which images deserve review, and how many real errors are found in the selected top ten percent? E3 asks whether the extra check really helps, by removing signals and matching computer time. E4 tests the same rule on a new generator, without retuning.

I will report the number of errors found and uncertainty ranges. The important comparison is whether the combined method finds more errors than the simple baselines under the same budget.

## Slide 10: How We Run the AI Judges

The setup is simple. I will run two open image judges one after another. There is no judge training.

The flow is: run Judge A, unload it, load Judge B, and run Judge B. The main costs are the number of images, the condition questions, and the extra checks used for comparison.

In week one, I will measure time, memory, failed runs, and total cost. This turns the workload description into a real resource estimate.

## Slide 11: Eight-Week Work Plan

Here is the eight-week plan.

In week one, I will read the closest papers, check the data, and run a small test on 300 to 500 examples. At the end of week one, there is a clear decision: good labels, manageable cost, enough shared errors, and a plausible extra signal. If these are not met, I will adjust or stop.

In week two, I will fix the data split and the review procedure. Weeks three and four are for the main tests. Weeks five and six are for removing signals, testing on new generators, and reviewing examples. Weeks seven and eight are for writing, updating the prior-work review, and checking that others can repeat the study.

If time is short, I will remove optional parts before weakening the main controls.

## Slide 12: Expected Results and Risks

What I will produce is a clear comparison of review strategies, their costs, and example mistakes.

The main risks are three: too much overlap with GenEval 2, noisy human scores, and too few shared mistakes. If a risk appears, I will narrow the claim, report the limit, or stop if the extra check does not help.

The final question stays simple: which signal finds errors that judge disagreement misses?

## Slide 13: Thank You

Thank you. I welcome questions about the research question, the human-review budget, the comparison with GenEval 2, and the feasibility checks planned for the first week.
