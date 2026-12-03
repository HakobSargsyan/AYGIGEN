# AygiGen — Soil Lab Report Extraction: Աշխատանքի պլան

**Ուղարկված է.** 28.11.2026 · **Ժամկետ.** 03.12.2026, 10:00 · **Ծախս.** ~3–4 ժամ
**Գլխավորը.** դիզայնը և որոշումների հիմնավորումը (ոչ թե polished կոդը)

**Բաշխում.**
- **01.12.** Փուլեր 0–3
- **02.12.** Փուլեր 4–6
- **03.12-ի առավոտ.** պահուստ / վերջնական ստուգում

---

## Առաջադրանքը համառոտ

Ֆերմերը ներբեռնում է հողի լաբորատոր անալիզի հաշվետվություն (PDF կամ լուսանկար)։ Համակարգը.

1. Կարդում է հաշվետվությունը (AI/LLM)։
2. Յուրաքանչյուր չափումը առաջարկում է որպես **կառուցվածքային արժեք**։
3. Backend-ը **ստուգում և պահպանում է** արժեքները։
4. Յուրաքանչյուր արժեքի հետ պահում է **հղում աղբյուրին** (էջ, տեքստ)։
5. **Լաբորատորիայի խորհուրդները** պահում է չափումներից առանձին։
6. Աշխատում է **տարբեր լաբորատորիաների, երկրների և լեզուների** հետ։

**Հանձնելու ենթակա.**
1. **Design** (DESIGN.md)
2. **Աշխատող առաջին տարբերակ + չափումներ** (GitHub repo)
3. **AI tools workflow-ի նկարագրություն**

---

## Փուլ 0 — Նախապատրաստում (~15 րոպե)

- [x] Բացել 2 կցված հաշվետվությունները և դնել `data/reports/`
- [x] Ներբեռնել Penn State AASL-ի tree fruit soil test report-ի նմուշը
- [x] Գտնել ևս 1–2 հանրային հաշվետվություն **այլ լեզվով** (DE / ES / RU և այլն). տես ներքևի ցուցակը
- [x] ~~Ներբեռնել ընտրված հանրային հաշվետվությունները~~ ներբեռնված են, բայց v1-ում չեն օգտագործվում (տես որոշումը ներքևում)

### Գտնված հանրային հաշվետվություններ (01.12.2026)

| # | Լեզու | Ինչ է | Էջ | Ինչու է օգտակար | Հղում |
|---|---|---|---|---|---|
| 1 | 🇩🇪 DE | **Bodengesundheitsdienst**-ի (EUF մեթոդ) նմուշային հաշվետվություն, դաշտ «Kreuzacker» | 2 | Կարճ, մաքուր։ Չափումներ + **Düngeempfehlung** (խորհուրդ) նույն էջում, ուստի հարմար է advice-ի տարանջատումը թեստավորելու համար։ EUF-ը այլ extraction մեթոդ է | https://www.bodengesundheitsdienst.de/wp-content/uploads/2025/05/Gruenland_DE-Muster_mLogo2025.pdf |
| 2 | 🇩🇪 DE | **AGROLAB** Prüfbericht + Düngeempfehlung (EIP Agrar SH նախագիծ) | 29 | Իրական առևտրային լաբորատորիա, երկար փաստաթուղթ։ Ստուգում է provenance-ը (ճիշտ էջ) և մի քանի նմուշ | https://www.eip-agrar-sh.de/fileadmin/download/1._Call/Innovation_Kompostsysteme/6_CVII_EIP_Kompost_KAK-Analyse_einer_Bodenprobe_gesamt_u.a.pdf |
| 3 | 🇷🇺 RU | **ՄՊՀ (МГУ) Analytical Center**-ի նմուշային Протокол испытаний (anonymized) | 4 | Կիրիլիցա, ԳՕՍՏ մեթոդներ, «ст. N из M» ձևաչափ։ Էկոլոգիական (SanPiN) և ագրոքիմիական ցուցանիշներ, ուստի պետք է ֆիլտրել scope-ը | https://eco.chem.msu.ru/upload/iblock/bdd/dsml1uk1v4iopdh4dgvijlu93fdl3tmh.pdf |
| 4 | 🇲🇽 ES | **ECOSUR**-ի (Մեքսիկա) Informe de resultados, 75 նմուշ | 7 | **Մեծ multi-sample աղյուսակներ**, Olsen P, իսպաներեն։ Լավ stress test է sample_id-ի համար | https://www.biodiversidad.gob.mx/media/1/region/files/proforco/17-Formato-presentacion-resultados.pdf |
| 5 | 🇺🇸 EN | Penn State AASL. Sample Report and Forms (agronomic) | — | Լրացուցիչ EN օրինակ (tree fruit-ինը պետք է գտնել նույն կայքում) | https://agsci.psu.edu/aasl/soil-testing/fertility/handbooks/agronomic/forms |

**Որոշում (02.12).** v1-ը կառուցում ենք **միայն 3 տրված հաշվետվության** վրա (AGRI Italy, Eurofins, Penn State)։ Լրացուցիչ 4 հաշվետվությունները տեղափոխված են `data/parked/`, դեռ չեն ջնջված։ Դրանք կօգտագործենք DESIGN.md-ում որպես test set-ի ընդլայնման օրինակներ։

~~**Առաջարկ.** test set-ի համար ընտրել~~ **#1 (DE), #3 (RU), #4 (ES)**։ #2-ը թողնել որպես «long document» edge case։
**Ուշադրություն.** RU-ն նաև **Armenian-ին մոտ օգտատերերի** համար ռեալիստիկ է (ԱՊՀ լաբորատորիաներ, ԳՕՍՏ)։
- [ ] Յուրաքանչյուրից պատրաստել **լուսանկարի տարբերակ** (հեռախոսով). ըստ ցանկության, Phase 5-ի photo slice-ի համար
- [x] Ստեղծել GitHub repo (private, `HakobSargsyan/AYGIGEN`)
- [x] Սկսել `AI_WORKFLOW.md`-ի գրառումները (լրացնել աշխատանքի ընթացքում, **միշտ անգլերեն**)
- [x] PDF-ները վերածել նկարների → `data/report_images/` (3 հաշվետվություն, 10 էջ, 200 DPI)

## Փուլ 1 — Հետազոտություն և schema (~40 րոպե)

Ուսումնասիրել բոլոր հաշվետվությունները և գրանցել տարբերությունները. **AI-ն կարդում է, մարդը ստուգում է**.

- [x] AI survey 3 հաշվետվության վրա → [`docs/report_survey.md`](docs/report_survey.md)
- [x] Մարդու ստուգում. survey-ի բաժին 7-ի checklist-ը (7 կետ) → 7/7 հաստատված (02.12)

Արդյունքները 3 հաշվետվության վրա (մանրամասները՝ survey-ի բաժին 2-ում).

- [x] **Անալիտների անունները.** ✅ Տարբեր են ամեն հաշվետվությունում. `Fosforo assim. P` / `P-plant available`, `P-soil stock` / `Phosphate (P2O5)`, `²P`
- [x] **Միավորները.** ✅ ppm, ‰, %, meq/100 g, dS/m / kg/ha, g/ha, mg/kg, µg/kg, mmol+/kg / lb/A։ Կա նաև P ↔ P2O5 (տարր վս. օքսիդ)։ `cmol/kg` չկա, փոխարենը `mmol+/kg` է
- [x] **Մեթոդը.** ✅ P-ն չափված է 4 մեթոդով. Olsen (IT), Mehlich-3 (US), CaCl2 և P-AL (NL)։ Մեթոդը գրված է 3 տարբեր տեղում. footer, ծանոթագրություն, ամեն տողում
- [x] **Detection limit.** ✅ Միայն Eurofins-ում (`Zn < 140 g/ha`)։ Թակարդ. `<` և `>` նաև target range-երում են
- [x] **Lab rating վս. recommendation.** ✅ Գնահատականները **երեքում էլ միայն գծապատկեր** են։ Խորհուրդը նման է չափման տողին (նույն սնուցիչ, նույն միավոր)։ AGRI-ում խորհուրդ չկա
- [x] **Մի քանի նմուշ.** ❌ Չկա, ամեն հաշվետվությունում 1 նմուշ է։ Schema-ն պահում է `samples[]`-ը, test set-ի բաց է։ Depth-ը նշված է միայն Eurofins-ում (20–30 սմ)

**Նոր գտածոներ.** AGRI-ի տեքստային շերտում Cu/B արժեքները սխալ տողերում են (նկարը ճիշտ է)։ Արժեքները կրկնվում են որպես հաշվարկված և չափված։ Penn State-ի ամսաթիվը երկիմաստ է (MM/DD)։ `A6`-ը երկու հաշվետվությունում էլ կա (հավանաբար նույն բլոկն է)։

### Output schema

- [x] JSON Schema → [`schema/soil_report.schema.json`](schema/soil_report.schema.json), հիմնավորումը՝ [`docs/schema.md`](docs/schema.md) (02.12)
- [x] Ստուգված Penn State-ի մասնակի օրինակով (schema 0 սխալ, grounding 13/13)։ Սա golden label չէ
- Բաց հարցերի համար ընտրված են v1 default-ներ (`docs/schema.md` §7), պետք է հաստատել փորձագետների հետ

Ստորև սկզբնական էսքիզն է (վերջնականը `docs/schema.md`-ում է).

| Բլոկ | Դաշտեր |
|---|---|
| **Report** | lab_name, country, language, report_date, document_type |
| **Samples** | sample_id, field/block name, depth, sampling date |
| **Measurements** | analyte_raw, analyte_code (կանոնիկ), value_raw, value (թիվ), qualifier (<, >), unit_raw, unit (կանոնիկ), method, sample_id, lab_rating (optional), **source** {page, verbatim text, bbox optional}, confidence |
| **Lab recommendations** | text (բնօրինակ), text_en (թարգմանություն), category, sample_id, source |
| **Warnings** | չճանաչված տողեր, անհամապատասխանություններ |

### Out of scope

- AygiGen-ը **սեփական** ագրոնոմիական խորհուրդ չի տալիս
- Փոխարկում տարբեր extraction մեթոդների միջև
- Ձեռագիր, բույսի հյուսվածքի և ջրի անալիզներ (detect և reject)
- Ավտոմատ պահպանում առանց մարդու հաստատման

## Փուլ 2 — Test set / ground truth (~40 րոպե)

- [x] ~~Pre-fill parser-ով~~ → փոխարինված. **golden-ը սևագրում է երկրորդ, ուժեղ LLM-ը** (Opus 5.5, `tools/make_golden.py`), իսկ feature-ը Haiku 5.5-ն է։ Երկուսն էլ կարգավորվում են `.env`-ում։ Parser չկա, տրամաբանությունը մեկն է բոլոր լաբերի համար
- [x] Converter. `tools/build_golden.py`, որը մերժում է չհաստատված տողերը և ստուգում schema-ն ու grounding-ը
- [ ] **Մարդու ստուգում.** ամեն տող համեմատել էջի հետ (սկսել `review_first.txt`-ից), ստուգել rating-ները և բաց թողնված տողերը, դնել `verified=y` → `build_golden.py`
- [x] Գրել **annotation guideline** → [`docs/annotation_guideline.md`](docs/annotation_guideline.md)
  - ինչն է measurement, ինչն է advice
  - ինչպես նշել աղբյուրը
  - ինչ անել, երբ արժեքը ընթեռնելի չէ

**Դիզայնում նկարագրել, թե ինչպես կարվի իրական աշխատանքում.**
- Ագրոնոմը սահմանում է կանոնիկ անալիտների ցուցակը և միավորները
- Product-ը որոշում է scope-ը և սխալների կարևորությունը (որ սխալներն են կրիտիկական)
- Երկու annotator, **inter-annotator agreement**, տարաձայնությունները լուծում է փորձագետը
- Stratification՝ ըստ լաբորատորիայի, երկրի, լեզվի և ֆորմատի (թվային PDF, սկան, լուսանկար)
- Նպատակը՝ 100–200 հաշվետվություն
- Dev և test set-երը բաժանված են. test set-ով prompt-ը **չի tune արվում**

## Փուլ 3 — Pipeline-ի կառուցում (~75 րոպե)

- [x] **Ingest.** ֆայլի տեսակի որոշում։ Թվային PDF-ից տեքստային շերտ, սկանից կամ լուսանկարից՝ էջերի նկարներ
- [x] **Extraction.** multimodal LLM + **structured output** (tool use կամ JSON schema), verbatim source text յուրաքանչյուր արժեքի համար
- [x] **Normalization.** analyte-ի կոդը տալիս է մոդելը (փակ բառապաշար), միավորների փոխարկումը՝ կոդը, **միայն** անվտանգ դեպքերում → `soil_extract/normalize.py`
- [x] **Validation** (backend-ի տրամաբանություն) → `soil_extract/checks.py`.
  - schema-ի վավերականություն
  - թույլատրելի միավորներ յուրաքանչյուր անալիտի համար
  - խելամիտ միջակայքեր (օր.՝ pH-ը 3–10 միջակայքում)
  - **Grounding check.** verbatim text-ը կա՞ նշված էջում (էժան hallucination detector)
- [x] **Routing.** `auto_ok` / `needs_review` / `rejected`։ Վերջնական հաստատումը միշտ մարդունն է
- [x] **CLI.** `report.pdf → proposals.json` → `python -m soil_extract`
- [x] Offline ստուգում. golden draft-երը որպես «մոդելի պատասխան»՝ 0 կեղծ ահազանգ, 7/7 միտումնավոր սխալ բռնված
- [x] **Առաջին իրական աշխատեցում.** Haiku 5.5, hybrid, $0.06 → `results/haiku55_hybrid/`։ Structured output-ի սահմանը (16 nullable դաշտ) → schema-ն prompt-ում + validation + 1 repair

## Փուլ 4 — Eval harness և մետրիկաներ (~40 րոպե)

- [x] Script, որը pipeline-ը աշխատեցնում է test set-ի վրա և համեմատում golden-ի հետ → `python -m evals.run all --name <run>` (scorer-ը ստուգված է golden-ի դեմ golden-ով և միտումնավոր սխալներով)
- [x] Առաջին թվերը draft golden-ի դեմ (provisional)
- [ ] Վերջնական թվեր ստուգված golden-ով

| Մետրիկա | Ինչու |
|---|---|
| **Hallucination rate** | Ամենակրիտիկականը. սխալ թիվը կարող է հանգեցնել սխալ պարարտացման |
| **Precision / Recall / F1** (match ըստ analyte + sample) | Արդյոք ամեն ինչ գտնվել է և արդյոք ավելորդ բան չկա |
| **Value accuracy** (numeric tolerance-ով) | Թվի ճշտությունը |
| **Unit / method accuracy** | Ճիշտ թիվը սխալ միավորով նույնպես սխալ է |
| **Provenance accuracy** (ճիշտ էջ + grounded text) | Առաջադրանքի պահանջ |
| **Advice leakage** | Խորհուրդը չպետք է հայտնվի measurement-ների մեջ |
| **Schema validity, latency, cost/report** | Production-ի համար |
| **Report-level perfect rate** | % հաշվետվություններ առանց որևէ սխալի |

- [x] Արդյունքներ ըստ հաշվետվության (= լաբ/լեզու)։ Լուսանկարի slice չկա. test set-ի բաց (DESIGN.md §7)
- [x] **Baseline.** նույն extraction-ը առանց ստուգումների, ստուգումների ներդրումը՝ catch / false-alarm rate (DESIGN.md §6)
- [x] **Release threshold-ներ** (առաջարկ) → DESIGN.md §6.
  - hallucination ≤ 0.5%
  - precision ≥ 98%
  - recall ≥ 95%
  - ոչ մի slice թիրախից ավելի քան 3 պունկտով ցածր չէ
  - նախորդ տարբերակի համեմատ regression չկա

## Փուլ 5 — Մոդելների համեմատություն (~30 րոպե)

- [x] **A.** PDF text → LLM (միայն տեքստ). rating-ները չի տեսնում
- [x] **B.** Էջի նկար → multimodal LLM
- [x] **C.** Hybrid (նկար + տեքստ). ընտրված է որպես default → [`results/comparison.md`](results/comparison.md)
- [ ] Մոդելներ. մեծ վս. փոքր. միայն Haiku 5.5 (բյուջե ~$0.17), Sonnet/Opus-ը՝ նույն հրամանով `--model`
- [x] Արդյունքների աղյուսակ. `results/comparison.md`, DESIGN.md §7
- [x] Ընտրություն **հիմնավորումով** (DESIGN.md §3)
- [x] Ազնիվ նշել. 3 հաշվետվությունը վիճակագրորեն փոքր է (DESIGN.md §4, §7)

## Փուլ 6 — DESIGN.md + README (~45 րոպե)

- [x] 1. Problem և scope / out of scope
- [x] 2. Output schema՝ բացատրությամբ
- [x] 3. Մոդելներ և մեթոդներ. ինչ համեմատվեց և ինչու ընտրվեց տվյալ տարբերակը
- [x] 4. Test set. ինչպես կառուցել փորձագետների հետ
- [x] 5. Մետրիկաներ, baseline, threshold-ներ
- [x] 6. Production.
  - **Ինտեգրացիա.** async job (upload → job_id → proposals)։ Backend-ը re-validates և ճշմարտության աղբյուրն է։ Պահվում են ֆայլը, model version-ը և prompt version-ը
  - **Regression-ներ.** eval-ը CI-ում յուրաքանչյուր PR-ի ժամանակ, golden set-ը որպես gate
  - **Մոնիտորինգ.** validation reject rate, **user edit rate**, latency, cost, drift նոր լաբորատորիաների և լեզուների գծով
  - **Feedback loop.** user corrections → triage → anonymize → test set (regression case)
- [x] 7. Արդյունքներ (աղյուսակ) և հայտնի սահմանափակումներ
- [x] 8. **AI tools.** ինչ գործիքներ և ինչ workflow։ Ինչ է արել AI-ն, ինչ է ստուգվել ձեռքով (golden set-ը սևագրել է Opus 5.5-ը, ձեռքով ստուգումը դեռ սպասվում է)

---

## Repo-ի կառուցվածքը

- `data/reports/`՝ մուտքային ֆայլեր
- `data/golden/`՝ ճիշտ պատասխաններ
- `src/`՝ ingest, extract, normalize, validate
- `eval/`՝ eval script և արդյունքներ
- `docs/`՝ annotation guideline
- `DESIGN.md`, `README.md`, `AI_WORKFLOW.md`

---

## Գլխավոր խորհուրդներ

- **Դիզայնը կարևոր է կոդից.** ժամանակը սպառվելու դեպքում կրճատել կոդը, ոչ թե DESIGN.md-ն
- **Ագրոնոմիական ըմբռնում.** method, detection limit, lab rating և advice-ը տարբեր բաներ են
- **Grounding check + human-in-the-loop.** վստահելիության ամենաուժեղ արգումենտները
- **AI workflow-ը գրանցել ընթացքում**, ոչ թե վերջում
