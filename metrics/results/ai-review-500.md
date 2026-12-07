# Đánh giá Weconomy trên 500 mẫu bằng AI

Đánh giá trên bản đồ thị local gồm 5.046 cạnh và 2.664 node. Lấy ngẫu nhiên không hoàn lại 250 mẫu mỗi nhóm với seed 20261127.
Ba agent chấm độc lập theo phần mẫu được giao. Mỗi mục được đối chiếu với bằng chứng trong gói review. Chấm cạnh theo hai đầu mút, loại và chiều quan hệ, trạng thái sự kiện và phạm vi. Chấm node theo danh tính, tên, loại và phạm vi.

| Nhóm | Đúng | Sai | Chưa rõ | Tỷ lệ AI chấm đúng | Khoảng Wilson 95% | Đồng thuận với lượt AI cũ | Cohen κ |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cạnh | 225 | 17 | 8 | 90.00% | 85.65%–93.13% | 94.00% | 0.551 |
| Node | 236 | 13 | 1 | 94.40% | 90.82%–96.64% | 96.00% | 0.530 |

Tỷ lệ chấm đúng dùng toàn bộ 250 mẫu làm mẫu số, kể cả các mục chưa rõ. Khoảng Wilson phản ánh biến động do lấy mẫu theo nhãn AI, chưa tính sai số của chính người chấm AI.
Lượt AI cũ được đối chiếu trên đúng từng mục và cùng bằng chứng. Độ đồng thuận đo tính nhất quán giữa hai lượt chấm. Precision đối chiếu với nhãn người hiện chưa có.

## Kết quả theo nhóm cạnh

| Loại | Tổng | Đúng | Sai | Chưa rõ |
|---|---:|---:|---:|---:|
| CO_INVESTED_WITH | 96 | 94 | 0 | 2 |
| INVESTED_IN | 69 | 63 | 5 | 1 |
| FOUNDED | 24 | 21 | 3 | 0 |
| CEO_OF | 10 | 10 | 0 | 0 |
| CO_FINANCED_WITH | 9 | 9 | 0 | 0 |
| ACQUIRED | 7 | 4 | 3 | 0 |
| COOPERATES_WITH | 6 | 5 | 0 | 1 |
| PARTNERED_WITH | 4 | 4 | 0 | 0 |
| SUBSIDIARY_OF | 4 | 2 | 1 | 1 |
| PART_OF | 3 | 0 | 3 | 0 |
| APPROVED | 2 | 2 | 0 | 0 |
| BOARD_MEMBER_OF | 2 | 0 | 0 | 2 |
| CONTRACTED_WITH | 2 | 2 | 0 | 0 |
| DEVELOPS | 2 | 1 | 1 | 0 |
| SUPPLIES_TO | 2 | 2 | 0 | 0 |
| AGREED_TO_ACQUIRE | 1 | 0 | 1 | 0 |
| FINANCED | 1 | 1 | 0 | 0 |
| INTEGRATES_WITH | 1 | 0 | 0 | 1 |
| INVESTIGATES | 1 | 1 | 0 | 0 |
| LENT_TO | 1 | 1 | 0 | 0 |
| OPERATES | 1 | 1 | 0 | 0 |
| PLANS_TO_INVEST_IN | 1 | 1 | 0 | 0 |
| SUED | 1 | 1 | 0 | 0 |

### Mục bị chấm sai hoặc chưa rõ (cạnh)

- `edge-00303` **Đà Nẵng-Seoul Start-up Innovation Centre / COOPERATES_WITH / DCAMP** (uncertain). The article links DCAMP training to the broader startup promotion effort, but the wording does not establish a direct collaboration between DCAMP and the named centre.
- `edge-01944` **Evolution Data Centres / INVESTED_IN / Evolution DC VN HCMC Data Centre** (uncertain). The licensed project will be developed by a joint venture listing Evolution among its investors. It does not identify a separately made investment by Evolution Data Centres in the project.
- `edge-04787` **The Production Board / CO_INVESTED_WITH / Craft Ventures** (uncertain). The financing report names David Friedberg and places The Production Board in parentheses. It does not clearly identify the firm, rather than Friedberg personally, as the investing party.
- `edge-00229` **SpaceX / INVESTED_IN / xAI** (incorrect). The source attributes the investment in xAI to Tesla and describes SpaceX taking over xAI. It does not report the asserted investment by SpaceX.
- `edge-01931` **Yang Wen Bin / BOARD_MEMBER_OF / Business Association of China in Viet Nam - HCM City Branch** (uncertain). The title is acting chairman of the regional association branch. The report does not identify the governing board or confirm that this title implies board membership.
- `edge-00680` **Ford Street Ventures / INVESTED_IN / Mackanic** (incorrect). Mackanic is the person raising funds for CivilGrid. Ford Street Ventures invested in CivilGrid, not an organization named Mackanic.
- `edge-00761` **UC Berkeley / FOUNDED / XDOF** (incorrect). The named founders are Philipp Wu and Fred Shentu. Their UC Berkeley affiliation does not make UC Berkeley the founder.
- `edge-01863` **EVNNPC / DEVELOPS / EVNNPC battery energy storage deployment at 70 substations** (incorrect). The reported event is arrangement of financing. The article describes deployment at 70 substations as planned, so it does not establish the unqualified reported DEVELOPS assertion.
- `edge-00331` **Riêng Google / SUBSIDIARY_OF / Alphabet** (incorrect). The entity is Google. The Vietnamese word Riêng is a discourse marker carried into the graph node name.
- `edge-00534` **CEO Dylan Field / FOUNDED / Figma** (incorrect). The founder is Dylan Field. CEO is his role and is incorrectly included in the canonical person name.
- `edge-00244` **Midas Capital / CO_INVESTED_WITH / LitUp** (uncertain). The article names both firms as investors in MViSTA, but the cooperation framework is still subject to due diligence and implementation agreements. A shared completed investment is not explicit.
- `edge-01882` **Momogi Group Vietnam / INVESTED_IN / Bibica Capital** (incorrect). The article reports registration to contribute capital, not a completed investment in Bibica Capital.
- `edge-01217` **Hateco / PART_OF / Liên Chiểu deep-sea port project** (incorrect). Hateco broke ground as a developer. The article describes the port as part of the Da Nang FTZ, not Hateco as a component of the port project.
- `edge-04909` **Strava / ACQUIRED / Cal AI** (incorrect). The article names MyFitnessPal as the buyer of Cal AI. Strava bought The Breakaway and Runna.
- `edge-01865` **Visual Comfort Vietnam Co Ltd / INVESTED_IN / Doi 30 Industrial Cluster** (incorrect). Visual Comfort invested in its own factory equipment and worker training. The industrial cluster is the factory location and source of a wastewater bottleneck, not the investment recipient.
- `edge-01224` **Hà Tĩnh Economic Zone Authority / PART_OF / LNG-integrated data centre project at Vũng Áng** (incorrect). The authority signed a deal to study a proposed data centre. The evidence does not establish it as a component or formal member of the project.
- `edge-01210` **ThaiBev / ACQUIRED / Sabeco** (incorrect). The source reports a purchase of a controlling shareholding. The graph's ACQUIRED definition excludes inferring company acquisition from a share purchase alone.
- `edge-00189` **The pair / FOUNDED / Upside Robotics** (incorrect). The subject 'The pair' is a generic coreference for two people, not a resolved founder entity.
- `edge-02286` **Simplismart / INTEGRATES_WITH / Dynamo inference software** (uncertain). Nvidia and Simplismart are working on technical integration around Dynamo. The article does not resolve whether a Simplismart–Dynamo integration is in effect.
- `edge-00478` **I / INVESTED_IN / Denali Therapeutics** (incorrect). The investor was an unnamed board member. The subject 'I' is the narrator and is not said to have invested.
- `edge-00932` **Hongkong Caterers Limited / AGREED_TO_ACQUIRE / Maxim's Caterers Limited** (incorrect). The source supports a signed restructuring with a future ownership transfer, but this edge has reported status where the AGREED_TO_ACQUIRE schema requires agreement_reported.
- `edge-00127` **BioSpring / SUBSIDIARY_OF / Tập đoàn PAN** (uncertain). The article calls BioSpring a PAN member unit and names its role in a joint offering, but does not establish a legal parent–subsidiary relationship.
- `edge-01043` **Trive Capital / ACQUIRED / Chaotic Moon** (incorrect). The source's 'respectively' maps Trive Capital to Hypergiant and Accenture to Chaotic Moon.
- `edge-01848` **Đinh Đức Thắng / BOARD_MEMBER_OF / Stavian Chemical** (uncertain). The article calls Đinh Đức Thắng Chairman of Stavian Chemical, but does not specify board chair or identify the governing body for the precise BOARD_MEMBER_OF predicate.
- `edge-01928` **China Railway Sixth Group Viet Nam Company Limited / PART_OF / Cát Linh–Hà Đông Urban Railway Project** (incorrect). The article identifies China Railway Sixth Group as an EPC contractor participating in the project, rather than an organizational component of the rail project.

## Kết quả theo nhóm node

| Loại | Tổng | Đúng | Sai | Chưa rõ |
|---|---:|---:|---:|---:|
| ORG | 178 | 168 | 9 | 1 |
| PERSON | 55 | 51 | 4 | 0 |
| GOV | 9 | 9 | 0 | 0 |
| PROJECT | 7 | 7 | 0 | 0 |
| ASSET | 1 | 1 | 0 | 0 |

### Mục bị chấm sai hoặc chưa rõ (node)

- `node-02690` **Orion (ORG)** (incorrect). Orion is Helion’s named fusion power plant, not an organization.
- `node-00362` **AI Hugging Face (ORG)** (incorrect). The article uses AI as a description of the company Hugging Face; AI Hugging Face is not its name.
- `node-00219` **Menlo Ventures and the Scaleup Europe Fund (ORG)** (incorrect). This node combines Menlo Ventures and the Scaleup Europe Fund, two investment entities.
- `node-00893` **Factory (ORG)** (incorrect). The node merges Matan Grinberg’s AI coding startup Factory with Simon Schaefer’s distinct Factory.
- `node-00323` **Mackanic (ORG)** (incorrect). Mackanic is the founder Josh Mackanic’s surname; the company named in the article is CivilGrid.
- `node-01600` **Menlo Ventures and its Anthology Fund (ORG)** (incorrect). The text names Menlo Ventures and its Anthology Fund separately; the combined phrase is not one organization name.
- `node-02742` **Bloomberg (ORG)** (incorrect). Bloomberg appears as the reporting source. The cloud contract is between Crusoe and Jane Street.
- `node-00341` **Zhang (PERSON)** (incorrect). The source gives the full name Zhang Yiming; the canonical node contains only a surname.
- `node-00466` **Polari Labs (ORG)** (uncertain). The source calls Polari Labs a tool; it does not establish a company of this name as distinct from the product.
- `node-00574` **Public Equity (ORG)** (incorrect). Public equity is a financial category in the expansion of PIPE, not an organization.
- `node-01565` **CNBC (PERSON)** (incorrect). CNBC is a media organization mentioned as the reporting venue, not a person or an investor here.
- `node-00786` **Liang (PERSON)** (incorrect). The source identifies founder Liang Wenfeng; the canonical node retains only his surname.
- `node-00718` **Bezos (PERSON)** (incorrect). The source identifies Jeff Bezos; the canonical node retains only his surname.
- `node-01288` **T (ORG)** (incorrect). The article names T. Rowe Price; T is a truncated organization name.
