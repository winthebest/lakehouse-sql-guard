# Rubric for judging a finding of a temporal-leakage checker

A checker read the SQL of a dbt project's ML training table and reported a *finding*: a place where
information that was not known at the prediction time (or the label itself) may reach a training
row or a feature. Rules: L1 reads the future (window looking at later rows); L2 latest row without a
time bound; L3 aggregate without an upper bound at the cutoff; L4 late-arriving data; L5 boundary
error; L6 use of the label or an outcome (a feature derived from the target, or the label used to
compute a feature or to select training rows); L7 the wall clock (CURRENT_TIMESTAMP and similar).

Judge each finding from the project's own files only (code, README, schema/yml, seeds, training
scripts). Say which of the four labels below applies. Labels are not a vote on the checker's
quality; they say what the project does.

## true
a real leak that reaches the model: the flagged column or table feeds a feature the project's training code uses, and it uses information that was not known at the prediction time. Selection on the outcome counts too: a filter that keeps or drops training rows by the value of the label itself (a comparison, a sign, a range or a list of values of the target column) is a leak when the rows it keeps feed training, whether or not the label also reaches a feature column, because the sample is then drawn using the answer. A test only for the presence of a label (`IS NOT NULL`, to drop rows that have no label yet) does not select by its value and is not this

Example: a training script lists `avg_discount` as a feature, and the model computing it aggregates every promotion with no bound at the cutoff; or a price model whose training table keeps only `WHERE price > 0` (and `price` is its target), so the rows were chosen by the value to predict

## true_not_actionable
a real leak in the SQL that does not reach the model, or that nobody would change: the column is not in the feature list of the training script, the table is not read for training, or the project's own text says it is a known approximation

Example: the model carries `days_to_churn` computed from future rows, but the training script selects only the columns named in its FEATURES list, which does not include it

## false
no leak: the information was known at the prediction time (a bound exists in a form the reviewer verified, or the project enforces it elsewhere and the file:line is cited), or the flagged column is the label or run metadata and is not a feature and no filter chooses training rows by its value (that is `true`, above), or the filter only drops rows that have no label

Example: a promotions table joined without a bound, but a test in the project fails the build when a promotion starts after the churn timestamp, so no later promotion reaches a row

## unsure
the two reviewers gave different labels, or the documents do not settle it for one of them

Example: a bound that depends on a variable whose value the project does not document

