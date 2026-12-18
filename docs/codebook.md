# Codebook

Every column is an ID, a fixed category, a number, a date, a URL, a name, or exact text. Empty means not applicable or not found. Fixed categories are listed for each column, and no cell holds a list.

## data/units.csv

One row per unit. Kenya is included with in_scope = false, since it holds a Network seat but has no unit. announced_date, instrument_date, and active_date repeat the earliest milestone of each type in milestones.csv, and are empty where none was found. resources_activity_date is the latest date in establishment.csv for the unit. established_date and established_route follow the founding rule (*Founding rule* below), and in_scope is true exactly when established_date is on or before October 31, 2026. unit_name is the current name; earlier names are in milestones.csv.

| Column | Type or values |
|---|---|
| unit_id | ID |
| jurisdiction | name as written in the source or as officially used |
| unit_name | name as written in the source or as officially used |
| in_scope | `true` or `false` |
| network_member | `true` or `false` |
| five_eyes | `true` or `false` |
| announced_date | `YYYY-MM-DD` |
| announced_by | `head_of_government`, `collective_executive`, `minister_or_agency`, `not_applicable` |
| instrument_date | `YYYY-MM-DD` |
| resources_activity_date | `YYYY-MM-DD` |
| established_date | `YYYY-MM-DD` |
| established_route | `instrument`, `resources_and_activity`, `not_established` |
| active_date | `YYYY-MM-DD` |
| legal_basis_type | `statute`, `executive_instrument`, `policy_document`, `announcement_only`, `not_applicable` |
| statutory_powers_over_developers | `true` or `false` |
| parent_powers_over_developers | `yes`, `not_found`, `not_checked`, `not_applicable` |
| parent_powers_holder | name as written in the source or as officially used |
| build_type | `new_dedicated_unit`, `designated_existing_body`, `coordinator_of_existing_bodies`, `network_seat_only` |
| araujo_2024_class | `first_wave`, `contemporaneous_distinct`, `potentially_similar_to_first_wave`, `potentially_new_trend`, `not_classified` |
| budget_status | `reported`, `not_found`, `none_dedicated`, `not_applicable` |
| staff_status | `reported`, `not_found`, `none_dedicated`, `not_applicable` |

Key: unit_id.

## data/unit_figures.csv

One row per sourced figure about a unit, i.e., each budget figure, each staff figure, and other unit fields where a source was found. Columns that do not apply to a figure_type are empty.

| Column | Type or values |
|---|---|
| figure_id | ID |
| unit_id | ID |
| figure_type | `budget`, `staff` |
| value | value of the type named in list_type |
| currency | `GBP`, `USD`, `EUR`, `JPY`, `SGD`, `CAD`, `AUD`, `KRW` |
| count_type | `exact`, `approximate`, `minimum` |
| budget_kind | `allocation`, `existing_base`, `budget_request`, `supplementary_budget`, `grant`, `announced_commitment` |
| budget_scope | `unit`, `host_body`, `predecessor_body` |
| staff_scope | `all_staff`, `all_staff_including_concurrent`, `technical_staff`, `safety_sub_unit`, `dedicated_posts` |
| period_start | `YYYY` |
| period_end | `YYYY` |
| date | `YYYY-MM-DD` |
| date_precision | `day`, `month`, `year`, `none` |
| source_type | `government`, `developer`, `secondary` |
| passage_id | ID |
| source_url | URL |
| evidence_quote | exact text |
| quote_language | `en`, `ja`, `ko`, `fr`, `de`, `zh`, `es`, `it`, `pt`, `nl`, `sw`, `no` |
| quote_translation_en | exact text |
| quote_translation_source | `not_applicable`, `official`, `machine`, `claude`, `professional` |
| quote_check | `full_source`, `matches_passage`, `matches_activity`, `site_blocked`, `not_yet_checked` |

Key: figure_id.

## data/mandates.csv

One row per verbatim passage extracted from a mandate document, with the document's details repeated on each row, and one row for each document from which no passage was extracted. Columns starting with doc_ describe the document. True or false columns give the units and codes of the document and of the passage. Passage columns are empty on rows without a passage.

| Column | Type or values |
|---|---|
| doc_id | ID |
| doc_title | exact text |
| doc_date | `YYYY-MM-DD` |
| doc_date_precision | `day`, `month`, `year`, `none` |
| doc_type | `statute`, `executive_order`, `decision`, `policy_paper`, `budget_document`, `press_release`, `speech`, `briefing_note`, `public_notice`, `report`, `web_page`, `news_article` |
| doc_legislative_status | `hard_law`, `soft_law`, `other` |
| doc_mandate_role | `founding`, `amendment`, `description` |
| doc_url | URL |
| doc_source_type | `government`, `developer`, `secondary` |
| doc_original_language | `en`, `ja`, `ko`, `fr`, `de`, `zh`, `es`, `it`, `pt`, `nl`, `sw`, `no` |
| doc_translation | `original`, `official_translation`, `unofficial_translation`, `machine_translation`, `unknown` |
| doc_translation_source | name as written in the source or as officially used |
| doc_status | `used`, `excluded`, `not_retrieved` |
| passage_id | ID |
| location | name as written in the source or as officially used |
| passage_text | exact text |
| passage_language | `en`, `ja`, `ko`, `fr`, `de`, `zh`, `es`, `it`, `pt`, `nl`, `sw`, `no` |
| passage_translation_en | exact text |
| passage_translation_source | `not_applicable`, `official`, `machine`, `claude`, `professional` |
| passage_quote_check | `full_source`, `matches_passage`, `matches_activity`, `site_blocked`, `not_yet_checked` |
| statement_type | `mandate`, `capability`, `resources`, `founding_event`, `completed_activity`, `unclear` |
| counted | `true` or `false` |
| exclusion_reason | `resources`, `completed_activity`, `unit_not_named`, `other_body`, `proposed_unit`, `no_unit` |
| access_search_match | exact text |
| access_reading | `model_access`, `testing_before_release`, `model_access_and_testing_before_release`, `release_timing_unclear`, `none`, `not_matched` |
| testing_stage | `pre_release`, `post_release`, `pre_and_post_release`, `not_specified`, `methods_only`, `not_applicable` |
| doc_unit_`<value>` | `true` or `false`, one column for each of `GBR`, `USA`, `EU`, `JPN`, `SGP`, `CAN`, `KOR`, `FRA`, `AUS`, `DEU`, `KEN` |
| doc_citation_`<value>` | `true` or `false`, one column for each of `UK_UNIT`, `US_UNIT`, `BLETCHLEY`, `SEOUL`, `PARIS`, `NETWORK` |
| unit_`<value>` | `true` or `false`, one column for each of `GBR`, `USA`, `EU`, `JPN`, `SGP`, `CAN`, `KOR`, `FRA`, `AUS`, `DEU`, `KEN` |
| function_`<value>` | `true` or `false`, one column for each of `ECO`, `ENF`, `EVAL`, `GOV`, `INT`, `MON`, `RES`, `STD` |
| framing_`<value>` | `true` or `false`, one column for each of `COMP`, `FRNT`, `HARM`, `INCL`, `RIVL`, `SECU`, `TRST` |
| risk_`<value>` | `true` or `false`, one column for each of `1_1`, `1_2`, `1_3`, `2_1`, `2_2`, `3_1`, `3_2`, `4_1`, `4_2`, `4_3`, `5_1`, `5_2`, `6_1`, `6_2`, `6_3`, `6_4`, `6_5`, `6_6`, `7_1`, `7_2`, `7_3`, `7_4`, `7_5`, `7_6`, `4_3_cyber`, `4_3_weapons` |
| target_`<value>` | `true` or `false`, one column for each of `developer_general_purpose`, `developer_specialized`, `deployer`, `governance_actor`, `user`, `infrastructure_provider`, `affected_stakeholder` |
| citation_`<value>` | `true` or `false`, one column for each of `UK_UNIT`, `US_UNIT`, `BLETCHLEY`, `SEOUL`, `PARIS`, `NETWORK` |

## data/activities.csv

One row per activity record, with an English translation of non-English quotes. True or false columns give the record's codes, partner units, exclusion reasons, and source languages.

| Column | Type or values |
|---|---|
| activity_id | ID |
| unit_id | ID |
| date | `YYYY-MM-DD` |
| date_precision | `day`, `day_or_month`, `on_or_before` |
| activity_type | `evaluation_report`, `joint_testing`, `agreement`, `guidance`, `research_output`, `convening`, `international_role`, `government_support`, `grant_or_program`, `enforcement_action`, `other` |
| evidence_quote | exact text |
| quote_language | `en`, `ja`, `ko`, `fr`, `de`, `zh`, `es`, `it`, `pt`, `nl`, `sw`, `no` |
| quote_translation_en | exact text |
| quote_translation_source | `not_applicable`, `official`, `machine`, `claude`, `professional` |
| source_url | URL |
| source_title | exact text |
| source_type | `government`, `developer`, `secondary` |
| attribution | `own`, `joint`, `parent_or_member` |
| evidence_strength | `strong`, `moderate`, `weak` |
| access_level | `none`, `methods_only`, `released_model`, `unreleased_model`, `unclear` |
| release_timing_evidence | `stated_pre_release`, `early_version`, `public_model`, `not_stated`, `not_applicable` |
| agreement_form | `bilateral`, `multilateral`, `not_applicable` |
| legislative_status | `soft_law`, `other`, `not_applicable` |
| counted | `true` or `false` |
| function_`<value>` | `true` or `false`, one column for each of `ECO`, `ENF`, `EVAL`, `GOV`, `INT`, `MON`, `RES`, `STD` |
| framing_`<value>` | `true` or `false`, one column for each of `COMP`, `FRNT`, `HARM`, `INCL`, `RIVL`, `SECU`, `TRST` |
| risk_`<value>` | `true` or `false`, one column for each of `1_1`, `1_2`, `1_3`, `2_1`, `2_2`, `3_1`, `3_2`, `4_1`, `4_2`, `4_3`, `5_1`, `5_2`, `6_1`, `6_2`, `6_3`, `6_4`, `6_5`, `6_6`, `7_1`, `7_2`, `7_3`, `7_4`, `7_5`, `7_6`, `4_3_cyber`, `4_3_weapons` |
| target_`<value>` | `true` or `false`, one column for each of `developer_general_purpose`, `developer_specialized`, `deployer`, `governance_actor`, `user`, `infrastructure_provider`, `affected_stakeholder` |
| partner_`<value>` | `true` or `false`, one column for each of `GBR`, `USA`, `EU`, `JPN`, `SGP`, `CAN`, `KOR`, `FRA`, `AUS`, `DEU`, `KEN` |
| excluded_`<value>` | `true` or `false`, one column for each of `parent_or_member_body`, `no_unit`, `weak_evidence` |
| source_language_`<value>` | `true` or `false`, one column for each of `en`, `ja`, `ko`, `fr`, `de` |
| quote_check | `full_source`, `matches_passage`, `matches_activity`, `site_blocked`, `not_yet_checked` |

Key: activity_id.

## data/lists.csv

One row per value of every open-ended list, e.g., an activity's developers or the models it tested. Filter by record_type and list_type.

| Column | Type or values |
|---|---|
| record_type | `unit`, `document`, `activity`, `network_role` |
| record_id | ID |
| list_type | `parent_body`, `issuer`, `actor_named`, `publisher`, `additional_source_url`, `other_partner`, `developer`, `model_tested` |
| value | value of the type named in list_type |

Key: record_type, record_id, list_type, value.

## data/network_roles.csv

One row per Network initiative and unit that took part in it, with the initiative's details repeated on each row.

| Column | Type or values |
|---|---|
| role_id | ID |
| initiative_id | ID |
| initiative | name as written in the source or as officially used |
| initiative_group | `joint_testing`, `research_and_guidance`, `meeting` |
| initiative_date | `YYYY-MM-DD` |
| initiative_date_precision | `day`, `month` |
| unit_id | ID |
| role | `led`, `took_part` |
| evidence_quote | exact text |
| source_url | URL |
| source_type | `government`, `developer`, `secondary` |
| source_record | ID |
| quote_check | `full_source`, `matches_passage`, `matches_activity`, `site_blocked`, `not_yet_checked` |

Key: role_id.

## data/milestones.csv

One row per dated founding milestone or rename of a unit or of the Network (entity_id NETWORK), each with a source and an exact quote. A unit has at most one announced and one active row, one or more instrument rows where it has a founding act, and any number of renamed and moved rows.

| Column | Type or values |
|---|---|
| milestone_id | ID |
| entity_id | ID |
| milestone_type | `announced`, `instrument`, `active`, `renamed`, `moved` |
| date | `YYYY-MM-DD` |
| date_precision | `day`, `month`, `year`, `on_or_before` |
| basis | `speech`, `press_release`, `policy_paper`, `predecessor_converted`, `ministerial_announcement`, `leadership_appointed`, `website_name_change`, `decision_adopted`, `entry_into_force`, `ministerial_meeting`, `launch_event`, `ministerial_launch`, `designation`, `statute_promulgated`, `national_security_council_decision`, `ministerial_setup`, `start_of_operations`, `statement_signed`, `mission_statement_adopted`, `first_meeting`, `network_meeting` |
| instrument_title | exact text |
| before | name as written in the source or as officially used |
| after | name as written in the source or as officially used |
| doc_id | ID |
| passage_id | ID |
| source_url | URL |
| evidence_quote | exact text |
| quote_language | `en`, `ja`, `ko`, `fr`, `de`, `zh`, `es`, `it`, `pt`, `nl`, `sw`, `no` |
| quote_translation_en | exact text |
| quote_translation_source | `not_applicable`, `official`, `machine`, `claude`, `professional` |
| source_type | `government`, `developer`, `secondary` |
| quote_check | `full_source`, `matches_passage`, `matches_activity`, `site_blocked`, `not_yet_checked` |

Key: milestone_id.

## data/events.csv

AI summits and Network meetings, used for founding timing, each with a source and an exact quote. Month-level events span the whole month.

| Column | Type or values |
|---|---|
| event_id | ID |
| event_name | name as written in the source or as officially used |
| event_type | `ai_summit`, `network_meeting` |
| start_date | `YYYY-MM-DD` |
| end_date | `YYYY-MM-DD` |
| date_precision | `day`, `month` |
| initiative_id | ID |
| source_url | URL |
| source_type | `government`, `developer`, `secondary` |
| evidence_quote | exact text |
| quote_language | `en`, `ja`, `ko`, `fr`, `de`, `zh`, `es`, `it`, `pt`, `nl`, `sw`, `no` |
| quote_check | `full_source`, `matches_passage`, `matches_activity`, `site_blocked`, `not_yet_checked` |

Key: event_id.

## data/unit_evidence.csv

The evidence for each unit field in units.csv that is not a label, a date taken from milestones.csv, or a status taken from unit_figures.csv, and for each parent body in lists.csv. A row points to a record already in the dataset, or gives its own source and exact quote, or says that no evidence was found or checked.

| Column | Type or values |
|---|---|
| unit_id | ID |
| field | `announced_by`, `network_member`, `five_eyes`, `legal_basis_type`, `statutory_powers_over_developers`, `parent_powers_over_developers`, `build_type`, `araujo_2024_class`, `parent_body` |
| value | value of the type named in list_type |
| evidence_basis | `dataset_record`, `source`, `not_found`, `not_checked`, `not_applicable` |
| record_table | `milestones`, `passages`, `documents`, `activities` |
| record_id | ID |
| source_url | URL |
| location | exact text |
| evidence_quote | exact text |
| quote_language | `en`, `ja`, `ko`, `fr`, `de`, `zh`, `es`, `it`, `pt`, `nl`, `sw`, `no` |
| quote_translation_en | exact text |
| quote_translation_source | `not_applicable`, `official`, `machine`, `claude`, `professional` |
| source_type | `government`, `developer`, `secondary` |
| quote_check | `full_source`, `matches_passage`, `matches_activity`, `site_blocked`, `not_yet_checked` |

Key: unit_id, field, value.

## data/activity_attachments.csv

One row per document attached to or linked from an activity's source page, e.g., the report a news post attaches or the press release it links to, with an exact quote checked against the document itself. `relation` says whether the page attaches the file or links to it. The activity's codes stay in activities.csv. attachment_url is empty for the 9 files attached to the Korean institute's pages, which are downloaded from the activity's source page under attachment_file_name, attachment_file_name is empty for linked documents and where the file name was not recorded, and document_date is empty where the document gives no date.

| Column | Type or values |
|---|---|
| attachment_id | ID |
| activity_id | ID |
| attachment_title | exact text |
| document_type | `report`, `paper`, `press_release`, `blog_post`, `table` |
| issuer | name as written in the source or as officially used |
| document_date | `YYYY-MM-DD` |
| date_precision | `day`, `month`, `year` |
| relation | `attached`, `linked` |
| attachment_file_name | exact text |
| attachment_url | URL |
| source_type | `government`, `developer`, `secondary` |
| evidence_quote | exact text |
| quote_language | `en`, `ja`, `ko`, `fr`, `de`, `zh`, `es`, `it`, `pt`, `nl`, `sw`, `no` |
| quote_translation_en | exact text |
| quote_translation_source | `not_applicable`, `official`, `machine`, `claude`, `professional` |
| quote_check | `full_source`, `matches_passage`, `matches_activity`, `site_blocked`, `not_yet_checked` |

Key: attachment_id.

## data/reporting_influence.csv

One row per statement by a developer that it changed a model, its safeguards, or a product because of a unit's findings. Each row is linked to the activity record whose source contains the statement. The table covers the sections on the institutes' testing in seven developer documents (README, *How records were collected and coded*) and is a lower bound.

| Column | Type or values |
|---|---|
| influence_id | ID |
| unit_id | ID |
| record_table | `activities` |
| record_id | ID |
| developer | name as written in the source or as officially used |
| link | `stated`, `implied` |
| source_url | URL |
| location | exact text |
| evidence_quote | exact text |
| quote_language | `en` |
| source_type | `developer` |
| quote_check | `full_source` |

Key: influence_id.

- **link.** `stated` where the source says the change responded to the unit's findings, and `implied` where it reports a change only after describing the findings.
- **unit_id.** The unit whose findings the statement concerns. A statement about both the UK and US units has one row for each, with the same quote.

## data/codes.csv

Function, framing, citation, risk, and target codes with their definitions. Framing and citation codes carry the pattern that applies them.

| Column | Type or values |
|---|---|
| dimension | `function`, `framing`, `citation`, `risk`, `target` |
| code | ID |
| label | name as written in the source or as officially used |
| definition | exact text |
| pattern | regular expression, applied case-insensitively |

Key: code.

## supplementary/framing_exclusions.csv

Phrases removed before framing patterns are matched, and single matches removed by hand.

| Column | Type or values |
|---|---|
| exclusion_type | `phrase_removed`, `match_removed` |
| pattern | regular expression, applied case-insensitively |
| record_id | ID |
| code | ID |
| reason | exact text |

## supplementary/search_strings.csv

Search strings written after collection by working back from the sources. The terms used during collection were not logged.

| Column | Type or values |
|---|---|
| string_id | ID |
| scope | `GBR`, `USA`, `EU`, `JPN`, `SGP`, `CAN`, `KOR`, `FRA`, `AUS`, `DEU`, `KEN`, `NETWORK`, `CANDIDATE`, `FIELD` |
| block | `names`, `official_sites`, `developers_and_agreements`, `unit_fields` |
| search_string | exact text, in Google search syntax |
| sources_matched | number |

Key: string_id.

- **block.** `names` holds the unit's names in English and its local language, including former names and, for Singapore, the authority the institute works with. `official_sites` requires an AI term in the local language and limits results to the government's sites. `developers_and_agreements` requires a developer name or an agreement term, a place name, and a topic term. `unit_fields` is the search for the Five Eyes field in `units.csv`.
- **sources_matched.** The number of rows for the string in `search_matches.csv`, i.e., dataset sources of any scope that the string matches.

## supplementary/search_matches.csv

One row per dataset source and search string that matches it. Every source that a record cites has at least one row. The four candidate documents listed as not retrieved are not sources of any quote and have no rows.

| Column | Type or values |
|---|---|
| source_key | URL, or the attachment_id of a file attached to a page |
| string_id | ID |
| match_basis | `title_or_quote`, `full_page` |

Key: source_key, string_id.

- **match_basis.** `title_or_quote` where the source's title or a quote the dataset takes from it contains a term from each bracket of the string and, for an `official_sites` string, the source's address is on a listed site. Dates are not tested, since some sources give none. `full_page` where the title and quotes lack the terms but the full page contains them, checked for three sources on November 18, 2026.

## supplementary/search_check.csv

One row per result of twelve queries built from the search strings and run with Claude's web search tool on November 18, 2026. The tool returns about ten results per query and accepts quoted phrases and a list of allowed sites, so the queries are shortened versions of the strings.

| Column | Type or values |
|---|---|
| query_id | ID |
| scope | `GBR`, `USA`, `EU`, `JPN`, `SGP`, `CAN`, `KOR`, `FRA`, `AUS`, `DEU`, `NETWORK`, `DEV` |
| query | exact text |
| site_limit | exact text |
| run_date | `YYYY-MM-DD` |
| rank | number |
| result_url | URL |
| result_class | `in_dataset`, `in_dataset_other_address`, `added_after_check`, `not_an_activity`, `outside_window` |
| dataset_record | ID |

Key: query_id, rank.

- **result_class.** `in_dataset` where the dataset cited the address at the time of the run. `in_dataset_other_address` where the dataset holds the same document or event under another address, given in dataset_record. `added_after_check` where the page records an output of a unit within the window that the dataset did not hold, and the record added for it is given in dataset_record. `not_an_activity` where the page does not record a dated output or event of a unit, e.g., a home page, an index, an FAQ, a job advertisement, or secondary commentary. `outside_window` where the page dates from after October 31, 2026.

## milestones.csv: what each milestone_type means

- `announced` is the first public statement that the government will create the unit.
- `instrument` is a founding act, i.e., a government body (a legislature, head of government, ministry, department, agency, or the European Commission) sets up or designates the unit by a law, an executive order, a decision, or a ministerial or departmental order. The body's own release counts when it states that the unit has been set up or designated, and a release saying that a unit will be set up is an `announced` row. instrument_title names the document. A unit can have several instrument rows, e.g., Korea's ministerial launch and its later statute, and instrument_date is the earliest.
- `active` is the first documented sign that the unit works, i.e., a launch event, start of operations, entry into force, or appointment of leadership. basis says which.
- `renamed` is a change of name, with the old and new names in before and after.
- `moved` is a move to a new parent body, with the new parent in after and the old parent in before where the source names it. Changes to what a unit is told to do are not milestones; they are documents in mandates.csv with doc_mandate_role `amendment`.
- date_precision `on_or_before` means the event happened by that date, e.g., a new name first seen on a website.

## Founding rule

- A unit is established on the earlier of two dates. The first is instrument_date, its earliest founding act (`instrument` in milestones.csv). The second is resources_activity_date, the first date by which a budget naming the unit, staff, and a counted activity record had all been documented (establishment.csv).
- A budget is a figure in unit_figures.csv from a budget document, an appropriation, or a government statement of funds that names the unit. Staff is a staff figure, or a government source naming the unit's appointed head. Activity is the unit's earliest counted record in activities.csv.
- established_route is `instrument` when the founding act comes first, `resources_and_activity` when the criteria come first, and `not_established` when neither date exists.
- Units in scope are those established by October 31, 2026. Countries whose institutes were announced, planned, proposed, or only signed up to by then are in candidates.csv.

## data/establishment.csv

One row per unit without a founding act and criterion of the founding rule. A row points to the record that shows the criterion, with the same date, or gives its own source and exact quote.

| Column | Type or values |
|---|---|
| unit_id | ID |
| criterion | `budget`, `staff`, `activity` |
| date | `YYYY-MM-DD` |
| record_table | `unit_figures`, `milestones`, `activities`, or empty when the row gives its own source |
| record_id | ID |
| source_url | URL |
| evidence_quote | exact text |
| quote_language | `en`, `ja`, `ko`, `fr`, `de`, `zh`, `es`, `it`, `pt`, `nl`, `sw`, `no` |
| source_type | `government`, `developer`, `secondary` |
| quote_check | `full_source`, `matches_passage`, `matches_activity`, `site_blocked`, `not_yet_checked` |

Key: unit_id and criterion.

## data/candidates.csv

One row per source on a country whose AI safety institute was announced, planned, proposed, or only signed up to, but not established by October 31, 2026. A country can have several rows.

| Column | Type or values |
|---|---|
| candidate_record_id | ID |
| country_code | ID |
| country | name as written in the source or as officially used |
| candidate_name | name as written in the source or as officially used |
| network_member | `true` or `false` |
| status | `announced`, `planned`, `proposed`, `signed_only` |
| status_date | `YYYY-MM-DD` |
| source_url | URL |
| evidence_quote | exact text |
| quote_language | `en`, `ja`, `ko`, `fr`, `de`, `zh`, `es`, `it`, `pt`, `nl`, `sw`, `no` |
| quote_translation_en | exact text |
| quote_translation_source | `not_applicable`, `official`, `machine`, `claude`, `professional` |
| source_type | `government`, `developer`, `secondary` |
| quote_check | `full_source`, `matches_passage`, `matches_activity`, `site_blocked`, `not_yet_checked` |

Key: candidate_record_id.

- `announced` means a government said it will set up an institute, `planned` means a policy or plan says it will, `proposed` means a budget proposal or an official's proposal not yet adopted, and `signed_only` means a party to the 2024 Seoul Statement of Intent without an announced institute.
- status says why a country falls outside the sample, since none of these is a founding act, and no row shows a budget naming the institute together with staff and activity.
- Norway's row quotes the AI Security Institutes tracker of Accelerate Europe (version 1.0.10), checked against its data file, since the Norwegian government's pages refuse the checking tool. Spain's row quotes the IA360 plan itself. Where a row's quote is also a passage in candidate_passages.csv, quote_check is `matches_passage`, i.e., IND-C01 (IND-D01-P004) and ESP-C01 (ESP-D01-P001).

## data/candidate_passages.csv

One row per verbatim passage from an official document about the planned or announced institute of a country in candidates.csv, with the document's details repeated on each row, and one row for each official document found but not retrieved. Passages on Kenya are in mandates.csv, since Kenya has a row in units.csv, so each passage sits in exactly one of the two files.

| Column | Type or values |
|---|---|
| country_code | ID |
| doc_id | ID |
| doc_title | exact text |
| doc_issuer | name as written in the source or as officially used |
| doc_date | `YYYY-MM-DD` |
| doc_date_precision | `day`, `month`, `year`, `none` |
| doc_type | `statute`, `executive_order`, `decision`, `policy_paper`, `budget_document`, `press_release`, `speech`, `briefing_note`, `public_notice`, `report`, `web_page`, `news_article` |
| doc_url | URL |
| doc_source_type | `government`, `developer`, `secondary` |
| doc_original_language | `en`, `ja`, `ko`, `fr`, `de`, `zh`, `es`, `it`, `pt`, `nl`, `sw`, `no` |
| doc_status | `used`, `not_retrieved` |
| passage_id | ID |
| location | name as written in the source or as officially used |
| passage_text | exact text |
| passage_language | `en`, `ja`, `ko`, `fr`, `de`, `zh`, `es`, `it`, `pt`, `nl`, `sw`, `no` |
| passage_translation_en | exact text |
| passage_translation_source | `not_applicable`, `official`, `machine`, `claude`, `professional` |
| passage_quote_check | `full_source`, `matches_passage`, `matches_activity`, `site_blocked`, `not_yet_checked` |
| passage_topic | `establishment`, `resources`, `mandate`, `other` |

Key: doc_id, passage_id.

- Only official documents are included, i.e., `doc_source_type` is `government` on every row. Statements reported only in news, e.g., the Malaysian Ministry of Digital's statement of 28 July 2026 as Bernama reported it, are not included.
- passage_topic takes the first value that applies. `establishment` is a statement about whether or when the institute is or will be set up, `resources` is a statement about its money, staff, or computing, `mandate` is a statement of its tasks or purpose, and `other` is anything else, e.g., the body it sits in.
- The passages are not coded for functions, framings, risks, or targets, and they are not counted in any analysis, since the institutes are outside the sample.
- `not_retrieved` marks an official document that the checking tool could not open, so no passage was taken from it. These are India's AI Governance Guidelines (IND-D03), whose recommendation on the institute IND-D02 reproduces, and Norway's budget press releases and budget proposal for 2027 (NOR-D01 to NOR-D03). Their titles and dates were read from search results.
- Every passage was checked against the full source in November 2026 by asking the checking tool whether the document holds the passage character for character, or by having it return the text in consecutive pieces. ESP-D01's translations are by Claude.
- MYS-D02 and MYS-D03 are pages of AI Malaysia Berhad, the national AI agency under the Ministry of Digital, and give no date. MYS-D02 lists the Malaysia AI Safety Institute as one of the agency's six functions, but AI Malaysia Bhd still named the institute's establishment as a priority on 12 September 2026 (MYS-C01), so Malaysia stays `announced`.
- No official document on Italy's or Indonesia's institute was found.

## Testing stage and release timing

- **testing_stage in mandates.** For passages coded for evaluation. `pre_release` means the passage refers to testing before deployment or release, `post_release` to systems already deployed, in use, or adopted, `pre_and_post_release` to both, `not_specified` to evaluation without saying when, and `methods_only` to evaluation methods, criteria, or benchmarks without testing models. Passages not coded for evaluation are `not_applicable`. Claude coded this from the passage text, and a second coder has not yet checked it.
- **release_timing_evidence in activities.** What the sources say about when a model was tested. `stated_pre_release` goes with access_level `unreleased_model`, `public_model` with `released_model`, and `not_applicable` with `none` and `methods_only`. Records with access_level `unclear` are `early_version` where a source mentions an early snapshot, checkpoint, or version, or early access, and `not_stated` otherwise.

## doc_mandate_role in mandates.csv

- `founding` is a document that creates or designates the unit or sets its first tasks, including a proposal for a unit that does not exist yet, e.g., Kenya's draft policy.
- `amendment` is a document that adds, removes, or refocuses tasks of an existing unit, e.g., the UK's February 2025 press release or the AI Act.
- `description` is a document that describes the unit's tasks without changing them, e.g., a briefing note, speech, budget request, or web page.
- Claude coded this from each document, and a second coder has not yet checked it.

## Notes on records added after the tracker check

- USA-A023 and USA-A045 both come from Anthropic's Claude Opus 4.5 system card. USA-A023 quotes the biological red-teaming section, which does not say when the testing took place, so it stays `unclear`. USA-A045 quotes section 7.5, which calls the testing pre-deployment.
- GBR-A080 is `unclear` because Google DeepMind's report says the institute was given versions of Gemini 4 Argon with and without full safety mitigations but not whether this came before release. The UK minister's speech of 12 October 2026, an additional source, does not say either.
- JPN-A028 quotes the heading in Japan's National Status Report 2025 that lists the Chief AI Officer guides among the institute's key actions, since the guides themselves name the institute only on their covers.
- USA-A046, the US institute's strategic vision, is `other`, since it sets out the institute's own plans rather than guidance for others.
- GBR-A090 to GBR-A113, USA-A047, and JPN-A032 to JPN-A036 come from reading the title of every tracker output the records did not yet cite. Each is dated by the date on the unit's own page, which can differ by a few days from the tracker's date.
- GBR-A094, the UK institute's research agenda, is `other`, since it sets out the institute's own priorities rather than guidance for others, as for USA-A046.
- GBR-A103 is the International AI Safety Report 2026, coded `joint` because the report lists UK institute staff among its contributors, while independent experts led by its chair wrote it. Its publisher is recorded as the Department for Science, Innovation and Technology, whose report number (DSIT 2026/001) it carries.
- GBR-A103's source_type is `government`, since the report is published by the UK government on behalf of the countries that back it, although the copy cited is on arXiv. AUS-A009's source_type is `secondary`, since its source is the Gradient Institute's page announcing the report the Australian institute commissioned from it.
- The Australian institute's report on epistemic safety in scalable oversight records the same research as AUS-A013, so its two pages are additional sources of AUS-A013 rather than a new record.
- AUS-A015 is `unclear`. The general manager says the institute did early testing of "a model like Astra that just got released" but not whether the testing came before release.
- KOR-A036 is `joint`. The institute's page says it took part in writing the Frontier AI Risk Update for the first half of 2026 with AI Risk Explorer and prepared the Korean edition, and the report (KOR-A036-D1) names AI Risk Explorer staff as its original authors and institute staff for review and the Korean edition. Its page and report were checked against copies the researcher supplied, since the site refuses the checking tool.
- USA-B03 and USA-B04 are ceilings ("up to") in the explanatory statements for fiscal years 2026 and 2024. AUS-B02 (AUD 3.5 million in 2025/26, from a news report) and the budget update's AUD 3.6 million for the same year differ, and both are kept with their sources.

## Documents without passages

- JP-03 is `excluded` because it is the Japanese original of JP-01, which quotes the Ministry of Economy, Trade and Industry's official English version of the same release.
- SG-05 is `excluded` because its page has no text beyond the title and date. It links to the 2026 Singapore Consensus, which sets research priorities rather than the unit's tasks.
- KE-01 is a call for comments on Kenya's draft policy (KE-03). It describes the consultation and states no tasks for a unit.
- US-01, US-04, and KE-03 have passages, but none is counted, and each passage's `exclusion_reason` says why.

## source_type: what kind of source a quote comes from

The same three values are used in every file that cites a source, i.e., `doc_source_type` in mandates.csv and `source_type` elsewhere. `government` and `developer` are primary sources.
- `government` is a government, parliament, or intergovernmental body, or a body hosting a unit, e.g., a ministry, agency, institute, the European Commission, or Nanyang Technological University for Singapore's institute.
- `developer` is an AI company, e.g., a system card or company announcement. These are kept apart because a developer reporting its own testing is a primary but interested source.
- `secondary` is anything else, e.g., news outlets, law firm notes, research papers, and reference works such as Wikipedia.

## Checks of quotes against full sources

- `quote_check` in milestones, events, unit_figures, unit_evidence, network_roles, activities, and activity_attachments, and `passage_quote_check` in mandates.csv, say whether the quote was found in its full source.
- The check was run in November 2026 by opening each source page or document, or a copy the researcher downloaded from the official site where the checking tool could not open it (DE-02, SG-01, KR-02, US-05, EU-01, KE-03, two Australian pages, and US-02, SG-02, KR-03, and KR-04, which the researcher pasted), and confirming the quote word for word, ignoring differences in quote marks, apostrophes, dashes, spacing, and abbreviation tooltips. Where the cited page could not be opened but another official copy of the same text could, e.g., a www variant, another copy of a system card PDF, or the same statement on another government site, `source_url` now points to the copy that was checked.
- Every quote in the dataset was found in its full source, i.e., all 347 activity quotes, all 484 mandate passages, and every quote in the other tables. GBR-B06, GBR-S02, and GBR-S03 were checked against the UK written answers 39199 and 33991 as the researcher copied them from the Parliament site, and AUS-S01 and AUS-A015 against the proof Hansard of the 18 September 2026 hearing (pages 26 and 25) that the researcher downloaded, since both sites refuse the checking tool. Some quotes were corrected during the check, e.g., where collection had added spaces or cut a sentence short, and the changes are listed in README.md. `site_blocked` and `not_yet_checked` remain in the codebook for records added later.
- **The records added after the tracker check** (GBR-A080 to GBR-A113, USA-A045 to USA-A047, JPN-A026 to JPN-A036, and KOR-A036) were checked by asking the checking tool whether the page holds the quoted text character for character, or by having it return the sentence in consecutive verbatim pieces, since it returns at most about 125 characters at a time. The same applies to their new budget figures.
- **Two checks were made differently.** SGP-A017's page would not give its full text to the checking tool, so the tool was asked whether the page holds the quoted sentence character for character, and it confirmed that it does. KOR-A002-D1's quote runs across a page break and a footnote in the report, so its two halves were checked separately.
- **Attachments.** Each quote in `activity_attachments.csv` was checked against the attached document the researcher downloaded. KOR-A023-D1 is a scanned report, so its quote was read from the page image. Translations of Korean attachment quotes are by Claude, except KOR-A035-D1, whose English comes from the page it is attached to, and KOR-A036-D1, which has a machine translation.
- **Passages from tables.** A table row is one passage, written as each column header and cell joined by " | ", e.g., KE-03-P009 and US-05-P004. The check confirmed every cell in the source table.
- **Passages in French and German.** `passage_text` holds the original-language sentence and `passage_translation_en` an English translation, as for activity quotes. The translations are machine translations, corrected by Claude where the check found errors (FR-01-P001, FR-01-P007, FR-02-P003, FR-02-P004, FR-02-P008, FR-02-P010, DE-02-P003, DE-02-P006). DE-02's English comes from a browser translation of the ministry's German page, and every DE-02 passage quotes the German original.

## Languages and translations

- **Language of a quote.** `quote_language`, or `passage_language` in mandates.csv, is the language of the quoted text itself. A quote is always in the language of the page or document it was copied from.
- **Documents not originally in English.** In mandates.csv, `doc_original_language` is the language the document was first issued in, and `doc_translation` says what the passages quote. `original` means the passages quote the original-language text. `official_translation` means they quote an English version published by the issuing government. `unofficial_translation` means they quote an English version by someone else, and `machine_translation` a machine translation.
- Mandate documents quoted in the original language, not English: DE-01, DE-02, FR-01, FR-02.
- Mandate documents quoted from an English translation: JP-01 (official translation, by Ministry of Economy, Trade and Industry); JP-02 (official translation, by Cabinet Office of Japan); KR-01 (official translation, by Ministry of Science and ICT); KR-02 (unofficial translation, by Future of Life Institute and ETRI). These passages are English text, so they have no separate translation, but the original-language text is the authoritative version.
- **Activities.** `source_language_<code>` columns mark every language the source page is available in, and `quote_language` the language quoted.
- **Who made each translation.** `quote_translation_source`, or `passage_translation_source` in mandates.csv and candidate_passages.csv, takes one of five values.
  - `not_applicable` means the quote is in English.
  - `official` means the source itself publishes the English text, e.g., KOR-A020, whose page carries the institute's own English version. For an attachment, the English may come from the page the file is attached to, e.g., KOR-A035-D1.
  - `machine` means a machine translation that no one has reviewed, made by the AI research agent during collection or by a browser.
  - `claude` means Claude wrote or corrected the translation after reading the original during the quote check.
  - `professional` means a professional translator has reviewed it. No translation has this value yet.
- Counts of non-English quotes by translation source. Activities: machine 41, claude 6, official 4. Mandate passages: machine 28, claude 8. Milestones: machine 5, claude 1. Unit_figures: machine 5. Unit_evidence: machine 1. Activity_attachments: claude 3, official 1, machine 1. Candidates: claude 1. Candidate passages: claude 6.
- Framing codes are matched on the English translation, so a change to a translation can change them. `validate.py` checks that the codes match the current translations.

## Fields based on the MIT AI Risk Initiative

These fields follow the MIT AI Risk Initiative's AI Governance Mapping project, which codes governance documents for legislative status, the 24 subdomains of the MIT AI Risk Domain Taxonomy, and actor types.
- **doc_legislative_status in mandates.** MIT's three categories, applied to each document through its doc_type. `hard_law` is a statute, binding decision, or executive order. `soft_law` is a policy paper or budget document, which sets out government policy without binding force. `other` is a press release, speech, briefing note, public notice, report, web page, or news article.
- **legislative_status in activities.** Set only for agreements, since an agreement can add a task to a unit's mandate. Memoranda, letters of intent, joint statements, and codes of practice are `soft_law`. USA-A036, a cooperative research and development agreement, is `other`, since it is a contract rather than a policy instrument. Every other activity is `not_applicable`.
- **risk_<code>.** One column for each MIT risk subdomain, e.g., `risk_4_3` for subdomain 4.3. A column is true where the passage or activity addresses that risk itself. A general reference to safety, risk, or governance does not count, following MIT's scoring note. MIT scores coverage from 1 to 3 for whole documents, and this dataset uses true or false because its records are single passages or quotes. `risk_4_3_cyber` and `risk_4_3_weapons` split subdomain 4.3, and `risk_4_3` alone marks other mass harm, e.g., national security risks in general.
- **target_<code>.** One column for each of the seven actor types on the MIT AI Risk Initiative's AI Ecosystem Actors pages, true where the passage or activity is aimed at that actor, i.e., its models, conduct, obligations, or decisions. These pages split AI developers into general-purpose and specialized. The definitions in `codes.csv` quote those pages, and each gives its page's address. The unit itself is never a target. Research grants and the research community have no target, since MIT's types do not include researchers.
- Claude coded risk and target columns for every passage and activity from its text, and a second coder has not yet checked them.

## What the true or false columns mean

- In `mandates.csv`, `doc_unit_<unit_id>` is true where the document covers that unit, and `doc_citation_<code>` where the citation pattern matches the document title.
- In `mandates.csv`, `unit_<unit_id>` is true where the passage applies to that unit, and `function_<code>`, `framing_<code>`, and `citation_<code>` where the passage has that code.
- In `activities.csv`, `function_<code>` and `framing_<code>` are true where the record has that code, `partner_<unit_id>` where that unit is a partner, `excluded_<reason>` where the record is excluded for that reason, and `source_language_<code>` where a source is in that language.

## lists.csv: what value holds for each list_type

| record_type | list_type | value |
|---|---|---|
| `unit` | `parent_body` | body the unit sits in or under |
| `document` | `issuer` | issuing body |
| `activity` | `actor_named` | how the source names the actor |
| `activity` | `publisher` | publisher of the source |
| `activity` | `additional_source_url` | URL of a further source |
| `activity` | `other_partner` | name of a partner that is not a unit |
| `activity` | `developer` | AI developer named |
| `activity` | `model_tested` | model named as tested |
| `network_role` | `publisher` | publisher of the role's source |

## unit_figures.csv: columns used by each figure_type

- `budget` uses value (amount), currency, budget_kind, budget_scope, period_start, and period_end.
- `staff` uses value (count), count_type, and staff_scope.
- All rows use date, date_precision, source_type, passage_id or source_url, evidence_quote, quote_language, quote_translation_en, and quote_check.

## Definitions of selected categories

- **announced_by.** `head_of_government` where the head of government announced the unit, `collective_executive` where an administration, commission, or council did, `minister_or_agency` where a minister or agency did, and `not_applicable` for Kenya. Coded from the source of the unit's announcement milestone. Korea's is coded from the ministry's launch release (KOR-M04), which records the president's commitment.
- **access_level.** `unreleased_model` only where the source says the testing was before deployment or release. `released_model` is testing of a publicly available model. `methods_only` is sharing evaluation methods without testing. `unclear` means the source does not say whether testing came before release, e.g., anonymized models or "early access". `none` means no model testing.
- **agreement_form.** `multilateral` for agreements with more than one counterpart signed as one instrument, i.e., EU-A014 (the general-purpose AI code of practice), JPN-A002, and KOR-A001. Other agreements are `bilateral`.
- **access_reading in mandates.** `model_access` means the passage gives or describes access to AI models for the unit. `testing_before_release` means it refers to evaluation before deployment or release. `release_timing_unclear` means it refers to evaluation whose timing could be before release but does not say so. `none` means the match is unrelated, e.g., "safe development and deployment of AI". `not_matched` means the passage did not match the search pattern.
- **build_type.** How the unit is built, i.e., a new dedicated unit, an existing body designated as the institute, a coordinator of existing agencies, or a Network seat without a unit.
- **araujo_2024_class.** The classification in Araujo et al. (2024), Understanding the first wave of AI safety institutes. Units founded after October 2024 are `not_classified`.
- **date_precision in activities.** `day_or_month` marks dates on the first of a month, which may be month-level dates. `on_or_before` means the activity happened by that date, e.g., KOR-A013, whose agreement a joint statement of 2 November 2025 already describes as being implemented.
- **quote_check.** `full_source` means the quote was found in the full source page or document, opened in November 2026. `matches_passage` means the quote is identical to a passage in `mandates.csv`, or, in candidates.csv, in `candidate_passages.csv`, and `matches_activity` that it is identical to an activity quote, so it inherits that record's check. `site_blocked` means the source site refuses automated access, so the quote needs a manual check. `not_yet_checked` means the quote has not yet been checked against the full source, because the checking tool could not open the page.
- **parent_powers_over_developers.** `yes` where a source shows a body above the unit holding a legal power to require action from AI developers, named in parent_powers_holder. `not_found` where no such source was found. `not_checked` where the sources were not searched for it. `not_applicable` for Kenya, which has no unit.
- **statutory_powers_over_developers.** `true` where a statute gives the unit itself such a power. `false` covers both a statute that gives the power to another body and no statute found, and unit_evidence.csv says which.

## unit_evidence.csv: how to read it

- One row per unit and field, or per unit and parent body. The fields covered are network_member, five_eyes, legal_basis_type, statutory_powers_over_developers, parent_powers_over_developers (whose row also supports parent_powers_holder), build_type, araujo_2024_class, and parent_body.
- Other unit columns need no row. jurisdiction and unit_name are labels, and the official names and renames are in milestones.csv. in_scope is false only for Kenya, which has no unit. announced_date, formalized_date, and active_date come from milestones.csv, and budget_status and staff_status from unit_figures.csv.
- `dataset_record` rows point to a record in the dataset, i.e., record_table `milestones` (milestone_id), `passages` (passage_id in mandates.csv), `documents` (doc_id in mandates.csv), or `activities` (activity_id). The quote is in that record.
- `source` rows give their own source_url, exact evidence_quote, and quote_check. location gives the section or table row where the quote is, where the page is long.
- `not_found` rows mean the dataset's sources were searched and nothing supports a positive value, so the value is false, `not_found`, or `not_classified`. `not_checked` and `not_applicable` rows match those values in units.csv.
