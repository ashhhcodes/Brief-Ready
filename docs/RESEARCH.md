# BriefReady | 20 research sources and engineering checks

We consulted available abstracts and selected paper sections during development. This targeted review includes surveys, preprints and a shared task. It expands on the [Round 1 references](../README.md#research-and-technical-references). The publications inform design choices and tests. We did not replicate the original experiments.

The [engine](../backend/app/engine) controls evidence and approval eligibility. The [ML modules](../backend/app/ml) suggest matches and question wording. We evaluated the current implementation with [automated tests](../backend/tests) and [development and synthetic checks](../eval/results/release). For example, one contrast test exposed a scope error in “Add search, not a blog.” The regression suite now checks both decisions and their exact quotes.

Some ideas remain proposals. Semantic diversity reranking, statistical calibration and a human usefulness study have not been implemented.

## 1. [NaPiRE • Méndez Fernández et al. (2017)](https://helda.helsinki.fi/server/api/core/bitstreams/0430edf3-ab73-4c22-b50e-448eaaa6be4d/content#page=18)

The industry survey asked organisations to rank requirements problems. In Table 9, 109 of 228 respondents placed incomplete or hidden requirements among their five most critical problems. A missing decision deserves explicit treatment even when a brief reads fluently.

**Application**  Keep unresolved fields visible and rank the most consequential gaps ahead of styling. A missing owner stays open even if a deadline is known.

**Check**  `test_missing_core_beats_style_and_optional_integration`

**Limit**  The survey measures perceived problems. It cannot predict the percentage of freelance quotes that fail.

## 2. [Requirements ambiguity • empirical mapping study (2015)](https://ieeexplore.ieee.org/document/7431303/)

The authors identified 174 studies and selected 28 with empirical evaluation. This gap matters because detecting a vague word and resolving uncertainty for a reader are different tasks.

**Application**  Track feature decisions separately. In “Add search and maybe a blog”, keep search on the checklist and ask about the blog.

**Check**  `test_tentative_action_stays_open`

**Limit**  A successful wording test does not establish whether two human readers agree on the scope.

## 3. [Descriptive Analysis of Negation Cues (2010)](https://aclanthology.org/L10-1229/)

This study examines how negation markers function in biomedical writing. Recognising a cue such as “not” is only the first step. A system must work out which part of the sentence the cue changes.

**Application**  Split explicit local contrasts while retaining the exact character positions. Test “Add search, not a blog” against “Add search but no blog” and a conditional control.

**Check**  `eval/contrast_review.py`

**Limit**  Biomedical text differs from client chat. The rule covers selected English constructions and can still miss an implicit reversal.

## 4. [FSARC • finer semantic conflict detection (2021)](https://arxiv.org/abs/2103.02255)

FSARC compares structured requirement components to detect contradictions. Two statements can concern the same object and disagree about the action. Conversely, sharing a technical topic does not establish a conflict.

**Application**  Check both orders of “No online checkout” and “Add checkout”. Suspend disputed work while preserving unrelated items. Treat an unrelated login decision independently.

**Check**  `test_alias_conflict_in_both_directions`

**Limit**  The product uses a small alias vocabulary. It does not implement the full semantic parser or inherit its accuracy.

## 5. [YamenTrace • Al-Msie’deen (2023)](https://arxiv.org/abs/2307.05188)

YamenTrace recovers links between requirements and source code using latent semantic indexing and formal concept analysis. Identifiers, comments and relationships provide several clues to the link. A reviewer can then inspect the affected artefacts.

**Application**  Here the original messages are available. Bind each extracted value to its source number and exact span. Recheck the link after an edit, including repeated text and emoji.

**Check**  `test_repeated_identical_quotes_keep_distinct_exact_offsets`

**Limit**  This transfers the traceability principle only. A stateless backend cannot recover replies that a caller omits.

## 6. [Learning to Ask Good Questions • Rao & Daumé (2018)](https://aclanthology.org/P18-1255/)

The authors model the value of a clarification through its possible answers. Their StackExchange data link posts, questions and responses. The important question is what a reply would change in the final decision.

**Application**  Put a contradiction before design preferences. When a Contact page is requested, clarify whether a form is needed before asking about form routing.

**Check**  `test_only_request_missing_form_details_then_close`

**Limit**  The ranking is a hand-written priority policy. Measuring expected benefit would require labelled replies and human utility judgements.

## 7. [Sentence-BERT • Reimers & Gurevych (2019)](https://aclanthology.org/D19-1410/)

A paired encoder produces reusable sentence vectors. Comparing vectors makes it practical to search a collection without running a joint model for every pair. Opposing requests can still share nearly all their vocabulary.

**Application**  Use MiniLM to suggest a field or retrieve wording. A small gap between its top two scores routes to review. The rules decide whether a feature is excluded.

**Check**  `test_close_top2_minilm_scores_route_to_needs_review`

**Limit**  The MiniLM checkpoint differs from the encoders evaluated in this paper. Similarity cannot establish approval.

## 8. [Selective QA under Domain Shift • Kamath et al. (2020)](https://aclanthology.org/2020.acl-main.503/)

This study examines when a QA system should decline to answer on unfamiliar examples. Ranking by model confidence alone can leave errors among the accepted answers. Error rates must be read together with coverage.

**Application**  Permit a weak match to return no advisory result. Preserve a template and track fallback counts across cases so a system that always declines cannot look perfect.

**Check**  `test_retriever_filters_to_open_fields_only_and_handles_weak_retrieval`

**Limit**  There is no trained domain-shift calibrator here. The tiny development sample cannot support a reliable risk curve.

## 9. [BM25 and Beyond • Robertson & Zaragoza (2009)](https://doi.org/10.1561/1500000019)

The probabilistic relevance framework explains why rare matches can matter more than common ones. Repeating a word has diminishing returns, and document length influences the score. This is useful when examples differ in length.

**Application**  Index local authored questions, keywords and intents. Use whole terms with k1 of 1.2 and b of 0.75. Give no lexical vote when the query has zero matching terms.

**Check**  `test_no_lexical_vote_for_unmatched_text`

**Limit**  These parameters are defaults. In a 30-example collection, term statistics are fragile and a high lexical score may still select the wrong decision state.

## 10. [Reciprocal Rank Fusion • Cormack et al. (2009)](https://lintool.github.io/robust04-analysis-papers/p758-cormack.pdf)

RRF combines the positions assigned by several rankers. A document near the top of both lists receives two contributions, even when the raw scores use different units. Rank fusion cannot correct a mistaken candidate pool.

**Application**  Filter field and state before combining BM25 and MiniLM. Sum 1 / (60 + rank) across lists in which the item appears. Break ties by stable ID.

**Check**  `test_rrf_formula_exact_value`

**Limit**  The small probes show no gain in first-choice hits. Separate the effect of filtering from the effect of adding a semantic ranker.

## 11. [Retrieval-Augmented Generation • Lewis et al. (2020)](https://arxiv.org/abs/2005.11401)

The original architecture conditions generation on retrieved passages from an external collection. It separates knowledge in parameters from knowledge that can be retrieved. Which collection is searched determines what kind of evidence the generator receives.

**Application**  Retrieve question examples for an unresolved field and ask local Qwen to draft a question. Keep client statements in a separate evidence path. A question example cannot supply a budget or date.

**Check**  `test_retrieval_filters_before_fusion`

**Limit**  This is retrieval-assisted drafting over 30 local examples. There is no joint retriever training, live web search or paper index in the runtime.

## 12. [ALCE • Gao et al. (2023)](https://aclanthology.org/2023.emnlp-main.398/)

ALCE evaluates generated answers with citations along several dimensions, including correctness and support. A citation can point to an existing document while failing to justify the statement beside it.

**Application**  Check the example ID, field, question intent and unsupported numbers. If a model invents a deadline, discard its wording and retain a safe question.

**Check**  `test_valid_citation_is_insufficient`

**Limit**  The checks are conservative heuristics. An apparently relevant paraphrase can still mislead a reader, so a human reviews the result.

## 13. [CheckList • Ribeiro et al. (2020)](https://aclanthology.org/2020.acl-main.442/)

CheckList organises tests by capability and behaviour. It distinguishes basic functionality, changes that should preserve a result and changes that should alter it. These checks can reveal failures hidden in aggregate scores.

**Application**  Start with a simple exclusion. Add an emoji or change punctuation and require exact spans. Change “add” to “maybe add” and require the task to disappear.

**Check**  `test_scope_is_local`

**Limit**  Hand-crafted coverage reflects the failures the authors anticipated. Keep novel user examples separate for later validation.

## 14. [HANS • McCoy et al. (2019)](https://aclanthology.org/P19-1334/)

HANS creates inference examples that break lexical overlap, subsequence and constituent heuristics. An inference model can accept an unsupported conclusion simply because the same words appear in its premise.

**Application**  Test a correct quote attached to a different commitment. Recheck the value, field and current decision even after the span matches exactly.

**Check**  `test_real_quote_cannot_support_a_different_commitment`

**Limit**  The backend checks supported formats. It can reject a legitimate free-form paraphrase. It is not a general inference model.

## 15. [Contrast Sets • Gardner et al. (2020)](https://aclanthology.org/2020.findings-emnlp.117/)

A small edit near a decision boundary can change the correct label while leaving most of the input intact. Scoring the original and variants together exposes unstable predictions that a case average can hide.

**Application**  Group short requests by feature pair. Require every variant to preserve the first feature and assign the correct status to the second. Count a group as correct only when all variants pass.

**Check**  `eval/contrast_review.py`

**Limit**  The same language patterns recur across feature pairs. Report group totals alongside case totals and disclose that the suite drove the fix.

## 16. [SQuAD 2.0 • Rajpurkar et al. (2018)](https://aclanthology.org/P18-2124/)

The benchmark pairs answerable questions with plausible questions that lack an answer in the passage. A nearby entity can tempt an extractor to fill a slot without supporting evidence.

**Application**  A Contact page alone cannot justify a contact form. Ask whether a form is wanted. Leave unsupported answers empty and block the added task.

**Check**  `test_blocks_unapproved_contact_form_when_contact_only_names_a_page`

**Limit**  Website scope is an evolving decision. A later reply can answer a previously unanswerable question, so rerun the check on the latest history.

## 17. [FActScore • Min et al. (2023)](https://aclanthology.org/2023.emnlp-main.741/)

The method decomposes long generations into small factual claims and checks each against a reference source. This avoids giving a whole paragraph credit when it combines supported and unsupported information.

**Application**  Validate each checklist line independently. In the Python replay, change ₹45,000 to ₹4,50,000 while keeping the citations. Block the budget and preserve supported page work.

**Check**  `test_replay_is_selective_and_repeatable`

**Limit**  A checklist line can still contain multiple claims. The replay demonstrates item-level isolation. It does not calculate FActScore or perform unrestricted claim decomposition.

## 18. [Maximal Marginal Relevance • Carbonell & Goldstein (1998)](https://www.cs.cmu.edu/afs/cs/Web/People/jgc/publication/MMR_DiversityBased_Reranking_SIGIR_1998.pdf#page=1)

MMR weighs query relevance against redundancy with already selected results. Under a tight output limit, a second version of the same question can displace another useful decision.

**Application**  Keep separate questions for an unresolved Contact requirement and an optional feature. Remove duplicate field and reason pairs. Compare with a semantic diversity penalty only if duplicate wording persists.

**Check**  `test_contact_question_and_tentative_feature_coexist`

**Limit**  Only deterministic deduplication is implemented. MMR remains an experiment because semantic similarity could suppress two distinct decisions.

## 19. [On Calibration of Modern Neural Networks • Guo et al. (2017)](https://proceedings.mlr.press/v70/guo17a)

The paper compares confidence with empirical correctness and evaluates post-training calibration methods such as temperature scaling. A score is useful as a probability only after checking its reliability on suitable data.

**Application**  Keep cosine similarity and the top-two margin as internal routing signals. Test close scores and human review. Do not display a percentage likelihood that a client approved a feature.

**Check**  `test_close_top2_minilm_scores_route_to_needs_review`

**Limit**  Temperature scaling for classifier logits cannot simply be applied to this tiny set of cosine scores. A future calibration study needs enough independent labels.

## 20. [ClariQ • Aliannejadi et al. (2020)](https://arxiv.org/abs/2009.11352)

The shared task separates recognising a need for clarification from selecting a useful follow-up in conversational search. A strong opening question can still become redundant when the conversation changes.

**Application**  Replay the request with a new reply and regenerate the open decisions. A confirmed search feature should close its earlier question. An unrelated reply should leave it open.

**Check**  `test_reply_closes_tentative_feature`

**Limit**  ClariQ concerns open-domain dialogue. BriefReady has a narrow English website vocabulary. Reviewer preference and time saved remain unmeasured.
