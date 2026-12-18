# rc-23-bundles-configuration-rules: reference

Moved out of SKILL.md to keep it short. Read for background.

## Moving a model to another org
The Metadata API carries only the definition shell, without the CML body or the constraint-object rows. To move a model:
1. Load the product data.
2. Write the CML and rows through the data and Tooling APIs.
3. Cycle the version.

Products match by Name, and components by composite key (including Sequence).

## Notes
- Known open item: the exact constraint-version resource path isn't in the Release 264 developer guide. Record the call that works on the validation org (or use the Constraint Builder buttons) before marking this validated.
- Source: Salesforce Revenue Cloud Base Foundations (Apache 2.0), product catalog modeling and constraint models, reviewed 05fd64ac. Paraphrased in our own words.
