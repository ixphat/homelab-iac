# NIST CSF 2.0 profile (from the CIS IG1 self-assessment)

Owner and assessor: Phat. Date: 2026-11-25. Snapshot of the [CIS IG1 self-assessment](../cis-ig1-assessment.md) and the [evidence index](../evidence-index.md) at commit `32c5193`; nothing here is rated on its own. Re-derive it when the assessment changes; next review 2027-02-15.

## Method

- **What this is**: a NIST CSF 2.0 Current Profile *derived* from the CIS Controls v8.1 IG1 self-assessment. It adds no new checks: every status comes from a CIS rating, and every evidence and risk ID from the evidence index (E-xxx in the [evidence log](../evidence-log.md), R-xxx in the [risk register](../risk-register.md)).
- **Mapping source**: CIS, *CIS Controls v8.1 Mapping to NIST CSF 2.0*, published 2024-06-25 (file dated 2024-06-24), from [cisecurity.org](https://www.cisecurity.org/insights/white-papers/cis-controls-v8-1-mapping-to-nist-csf-2-0), read 2026-11-23. Licence [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/): the file is cited, not copied into the repo; the safeguard → Subcategory pairs and relationship labels below are CIS's, unchanged. Subcategory wording is NIST's (CSF 2.0, NIST CSWP 29). Current CIS Controls: <https://www.cisecurity.org/controls/>.
- **Versions**: the assessment uses CIS v8.1 (IDs checked against the v8.1.2 spreadsheet); the mapping's 56 IG1 safeguards match it 56/56, so there are no numbering differences.
- **Only CIS's links are used.** CIS "leans towards under-mapping": 35 of the 56 IG1 safeguards have no CSF 2.0 link. They are listed in the [appendix](#appendix-ig1-safeguards-cis-does-not-map-to-csf-20) with their status; no owner-made links.
- **Relationship** (CIS's terms, read "safeguard is ... of the Subcategory"): *Equivalent* = same outcome; *Superset* = the safeguard is broader; *Subset* = the safeguard covers only part of the Subcategory.
- **Primary link**: where one safeguard maps to several Subcategories, the Equivalent one is primary, else the first in the CIS file; the others are marked "secondary". CIS names no primary; this is only for reading the table.
- **Roll-up per Subcategory** (all mapped IG1 safeguards):
  - N/A safeguards (➖) are left out. If only N/A ones are left: **N/A (out of scope: one-person lab, no workforce)**.
  - **Implemented**: every remaining safeguard is ✅ **and** at least one link is Equivalent or Superset.
  - **Partial (subset coverage)**: every remaining safeguard is ✅, but all links are Subset, so the evidence proves only part of the outcome.
  - **Partial**: a mix of ✅ and 🟡 (or all 🟡).
  - **Not implemented**: all ❌ (none today).
  - **No evidence (no IG1 mapping)**: no IG1 safeguard maps to it. This does not mean "not done"; this view cannot rate it. The gap note says whether CIS maps only IG2/IG3 safeguards or none at all.
- **Out of scope** as in the assessment: phones and household devices, third-party SaaS beyond their account security.

## Current Profile summary

| Function | Subcategories | Implemented | Partial | Partial (subset) | N/A | No evidence (no IG1 mapping) | Implemented of 106 view | Implemented of mapped view |
|---|---|---|---|---|---|---|---|---|
| Govern (GV) | 31 | 0 | 0 | 2 | 1 | 28 | 0/31 | 0/3 |
| Identify (ID) | 21 | 5 | 2 | 1 | 0 | 13 | 5/21 | 5/8 |
| Protect (PR) | 22 | 1 | 0 | 6 | 1 | 14 | 1/22 | 1/8 |
| Detect (DE) | 11 | 0 | 0 | 1 | 0 | 10 | 0/11 | 0/1 |
| Respond (RS) | 13 | 0 | 0 | 2 | 0 | 11 | 0/13 | 0/2 |
| Recover (RC) | 8 | 0 | 0 | 1 | 0 | 7 | 0/8 | 0/1 |
| **Total** | **106** | **6** | **2** | **13** | **2** | **83** | **6/106** | **6/23** |

**Why the 106 view is low**: IG1 is CIS's 56 basic safeguards, and CIS maps them to only 23 of CSF's 106 Subcategories. The other 83 cannot be rated from a CIS IG1 assessment at all (58 have no CIS safeguard in any group; 25 map only to IG2/IG3 safeguards). So 6/106 measures how much of CSF this view reaches, not how secure the lab is; 6/23 is the rating of what it does reach. Within the 23, thirteen are "partial (subset coverage)" by rule: their safeguards are ✅ but CIS says they cover only part of the outcome.

## Current Profile

| Function | Category | Subcategory | Mapped IG1 safeguard(s) (relationship) | CIS status | Evidence | Risks | Gap note |
|---|---|---|---|---|---|---|---|
| Govern | GV.OC Organizational Context | **GV.OC-01** The organizational mission is understood and informs cybersecurity risk management | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Govern | GV.OC Organizational Context | **GV.OC-02** Internal and external stakeholders are understood, and their needs and expectations regarding cybersecurity risk management are understood and considered | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Govern | GV.OC Organizational Context | **GV.OC-03** Legal, regulatory, and contractual requirements regarding cybersecurity - including privacy and civil liberties obligations - are understood and managed | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Govern | GV.OC Organizational Context | **GV.OC-04** Critical objectives, capabilities, and services that stakeholders depend on or expect from the organization are understood and communicated | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Govern | GV.OC Organizational Context | **GV.OC-05** Outcomes, capabilities, and services that the organization depends on are understood and communicated | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Govern | GV.RM Risk Management Strategy | **GV.RM-01** Risk management objectives are established and agreed to by organizational stakeholders | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Govern | GV.RM Risk Management Strategy | **GV.RM-02** Risk appetite and risk tolerance statements are established, communicated, and maintained | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Govern | GV.RM Risk Management Strategy | **GV.RM-03** Cybersecurity risk management activities and outcomes are included in enterprise risk management processes | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Govern | GV.RM Risk Management Strategy | **GV.RM-04** Strategic direction that describes appropriate risk response options is established and communicated | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Govern | GV.RM Risk Management Strategy | **GV.RM-05** Lines of communication across the organization are established for cybersecurity risks, including risks from suppliers and other third parties | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Govern | GV.RM Risk Management Strategy | **GV.RM-06** A standardized method for calculating, documenting, categorizing, and prioritizing cybersecurity risks is established and communicated | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Govern | GV.RM Risk Management Strategy | **GV.RM-07** Strategic opportunities (i.e., positive risks) are characterized and are included in organizational cybersecurity risk discussions | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Govern | GV.RR Roles, Responsibilities, and Authorities | **GV.RR-01** Organizational leadership is responsible and accountable for cybersecurity risk and fosters a culture that is risk-aware, ethical, and continually improving | 14.1 (Subset, secondary) | 14.1 ➖ | — | — | 14.1: Revisit if anyone else gets admin access |
| Govern | GV.RR Roles, Responsibilities, and Authorities | **GV.RR-02** Roles, responsibilities, and authorities related to cybersecurity risk management are established, communicated, understood, and enforced | — | — | — | — | CIS maps only IG2/IG3 safeguards: 14.9 |
| Govern | GV.RR Roles, Responsibilities, and Authorities | **GV.RR-03** Adequate resources are allocated commensurate with cybersecurity risk strategy, roles and responsibilities, and policies | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Govern | GV.RR Roles, Responsibilities, and Authorities | **GV.RR-04** Cybersecurity is included in human resources practices | 6.1 (Subset), 6.2 (Subset) | 6.1 ✅, 6.2 ✅ | E-016, E-035 | — | CIS links are Subset only: the safeguards cover part of this outcome |
| Govern | GV.PO Policy | **GV.PO-01** Policy for managing cybersecurity risks is established based on organizational context, cybersecurity strategy, and priorities and is communicated and enforced | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Govern | GV.PO Policy | **GV.PO-02** Policy for managing cybersecurity risks is reviewed, updated, communicated, and enforced to reflect changes in requirements, threats, technology, and organizational mission | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Govern | GV.OV Oversight | **GV.OV-01** Cybersecurity risk management strategy outcomes are reviewed to inform and adjust strategy and direction | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Govern | GV.OV Oversight | **GV.OV-02** The cybersecurity risk management strategy is reviewed and adjusted to ensure coverage of organizational requirements and risks | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Govern | GV.OV Oversight | **GV.OV-03** Organizational cybersecurity risk management performance is measured and reviewed for adjustments needed | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Govern | GV.SC Cybersecurity Supply Chain Risk Management | **GV.SC-01** A cybersecurity supply chain risk management program, strategy, objectives, policies, and processes are established and agreed to by organizational stakeholders | — | — | — | — | CIS maps only IG2/IG3 safeguards: 15.2 |
| Govern | GV.SC Cybersecurity Supply Chain Risk Management | **GV.SC-02** Cybersecurity roles and responsibilities for suppliers, customers, and partners are established, communicated, and coordinated internally and externally | — | — | — | — | CIS maps only IG2/IG3 safeguards: 15.4 |
| Govern | GV.SC Cybersecurity Supply Chain Risk Management | **GV.SC-03** Cybersecurity supply chain risk management is integrated into cybersecurity and enterprise risk management, risk assessment, and improvement processes | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Govern | GV.SC Cybersecurity Supply Chain Risk Management | **GV.SC-04** Suppliers are known and prioritized by criticality | 15.1 (Subset) | 15.1 ✅ | — | — | CIS links are Subset only: the safeguards cover part of this outcome |
| Govern | GV.SC Cybersecurity Supply Chain Risk Management | **GV.SC-05** Requirements to address cybersecurity risks in supply chains are established, prioritized, and integrated into contracts and other types of agreements with suppliers and other relevant third parties | — | — | — | — | CIS maps only IG2/IG3 safeguards: 15.4 |
| Govern | GV.SC Cybersecurity Supply Chain Risk Management | **GV.SC-06** Planning and due diligence are performed to reduce risks before entering into formal supplier or other third-party relationships | — | — | — | — | CIS maps only IG2/IG3 safeguards: 15.5 |
| Govern | GV.SC Cybersecurity Supply Chain Risk Management | **GV.SC-07** The risks posed by a supplier, their products and services, and other third parties are understood, recorded, prioritized, assessed, responded to, and monitored over the course of the relationship | — | — | — | — | CIS maps only IG2/IG3 safeguards: 15.6 |
| Govern | GV.SC Cybersecurity Supply Chain Risk Management | **GV.SC-08** Relevant suppliers and other third parties are included in incident planning, response, and recovery activities | — | — | — | — | CIS maps only IG2/IG3 safeguards: 15.4 |
| Govern | GV.SC Cybersecurity Supply Chain Risk Management | **GV.SC-09** Supply chain security practices are integrated into cybersecurity and enterprise risk management programs, and their performance is monitored throughout the technology product and service life cycle | — | — | — | — | CIS maps only IG2/IG3 safeguards: 15.6 |
| Govern | GV.SC Cybersecurity Supply Chain Risk Management | **GV.SC-10** Cybersecurity supply chain risk management plans include provisions for activities that occur after the conclusion of a partnership or service agreement | — | — | — | — | CIS maps only IG2/IG3 safeguards: 15.7 |
| Identify | ID.AM Asset Management | **ID.AM-01** Inventories of hardware managed by the organization are maintained | 1.1 (Equivalent) | 1.1 ✅ | E-016, E-017, E-036, E-044, E-067, E-079 | — | — |
| Identify | ID.AM Asset Management | **ID.AM-02** Inventories of software, services, and systems managed by the organization are maintained | 2.1 (Subset) | 2.1 🟡 | E-090, E-098, E-101 | R-031 | 2.1: PC software not inventoried; packages that come with base images not listed; findings in B-31 |
| Identify | ID.AM Asset Management | **ID.AM-03** Representations of the organization's authorized network communication and internal and external network data flows are maintained | — | — | — | — | CIS maps only IG2/IG3 safeguards: 3.8 |
| Identify | ID.AM Asset Management | **ID.AM-04** Inventories of services provided by suppliers are maintained | 15.1 (Subset, secondary) | 15.1 ✅ | — | — | CIS links are Subset only: the safeguards cover part of this outcome |
| Identify | ID.AM Asset Management | **ID.AM-05** Assets are prioritized based on classification, criticality, resources, and impact on the mission | — | — | — | — | CIS maps only IG2/IG3 safeguards: 3.7 |
| Identify | ID.AM Asset Management | **ID.AM-07** Inventories of data and corresponding metadata for designated data types are maintained | 3.2 (Equivalent) | 3.2 ✅ | E-100 | — | 3.2: "unverified" markers are scope notes (host defaults, settings made by hand on the PCs), checked at the next home visit / admin PC session; the owner's other PC files are out of scope |
| Identify | ID.AM Asset Management | **ID.AM-08** Systems, hardware, software, services, and data are managed throughout their life cycles | 1.1 (Subset, secondary), 3.5 (Subset) | 1.1 ✅, 3.5 🟡 | E-016, E-017, E-029, E-030, E-036, E-044, E-067, E-079 | — | 3.5: Procedure written 2026-11-20 ([data-disposal.md](../policies/data-disposal.md): crypto-erase for the PCs, disk-level erase for pve, hard rule for the data disk) but never used, so no evidence yet; routine deletes are plain `rm` (E-029 used a checksummed keep list) → B-08. 2026-11-21: rated 🟡: the written procedure is a partial control; ✅ once its first real use is logged as evidence |
| Identify | ID.RA Risk Assessment | **ID.RA-01** Vulnerabilities in assets are identified, validated, and recorded | 7.1 (Superset) | 7.1 ✅ | E-012, E-090 | — | — |
| Identify | ID.RA Risk Assessment | **ID.RA-02** Cyber threat intelligence is received from information sharing forums and sources | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Identify | ID.RA Risk Assessment | **ID.RA-03** Internal and external threats to the organization are identified and recorded | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Identify | ID.RA Risk Assessment | **ID.RA-04** Potential impacts and likelihoods of threats exploiting vulnerabilities are identified and recorded | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Identify | ID.RA Risk Assessment | **ID.RA-05** Threats, vulnerabilities, likelihoods, and impacts are used to understand inherent risk and inform risk response prioritization | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Identify | ID.RA Risk Assessment | **ID.RA-06** Risk responses are chosen from the available options, prioritized, planned, tracked, and communicated | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Identify | ID.RA Risk Assessment | **ID.RA-07** Changes and exceptions are managed, assessed for risk impact, recorded, and tracked | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Identify | ID.RA Risk Assessment | **ID.RA-08** Processes for receiving, analyzing, and responding to vulnerability disclosures are established | 7.2 (Superset) | 7.2 ✅ | E-090, E-091 | R-040, R-041, R-042 | — |
| Identify | ID.RA Risk Assessment | **ID.RA-09** The authenticity and integrity of hardware and software are assessed prior to acquisition and use | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Identify | ID.RA Risk Assessment | **ID.RA-10** Critical suppliers are assessed prior to acquisition | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Identify | ID.IM Improvement | **ID.IM-01** Improvements are identified from evaluations | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Identify | ID.IM Improvement | **ID.IM-02** Improvements are identified from security tests and exercises, including those done in coordination with suppliers and relevant third parties | 7.2 (Superset, secondary) | 7.2 ✅ | E-090, E-091 | R-040, R-041, R-042 | — |
| Identify | ID.IM Improvement | **ID.IM-03** Improvements are identified from execution of operational processes, procedures, and activities | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Identify | ID.IM Improvement | **ID.IM-04** Cybersecurity plans that affect operations are established, communicated, maintained, and improved | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Protect | PR.AA Identity Management, Authentication, and Access Control | **PR.AA-01** Identities and credentials for authorized users, services, and hardware are managed by the organization | 5.1 (Subset) | 5.1 ✅ | E-016, E-035 | — | CIS links are Subset only: the safeguards cover part of this outcome |
| Protect | PR.AA Identity Management, Authentication, and Access Control | **PR.AA-02** Identities are proofed and bound to credentials based on the context of interactions | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Protect | PR.AA Identity Management, Authentication, and Access Control | **PR.AA-03** Users, services, and hardware are authenticated | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Protect | PR.AA Identity Management, Authentication, and Access Control | **PR.AA-04** Identity assertions are protected, conveyed, and verified | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Protect | PR.AA Identity Management, Authentication, and Access Control | **PR.AA-05** Access permissions, entitlements, and authorizations are defined in a policy, managed, enforced, and reviewed, and incorporate the principles of least privilege and separation of duties | 5.1 (Subset, secondary) | 5.1 ✅ | E-016, E-035 | — | CIS links are Subset only: the safeguards cover part of this outcome |
| Protect | PR.AA Identity Management, Authentication, and Access Control | **PR.AA-06** Physical access to assets is managed, monitored, and enforced commensurate with risk | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Protect | PR.AT Awareness and Training | **PR.AT-01** Personnel are provided awareness and training so they possess the knowledge and skills to perform general tasks with security risks in mind | 14.1 (Equivalent) | 14.1 ➖ | — | — | 14.1: Revisit if anyone else gets admin access |
| Protect | PR.AT Awareness and Training | **PR.AT-02** Individuals in specialized roles are provided awareness and training so they possess the knowledge and skills to perform relevant tasks with security risks in mind | — | — | — | — | CIS maps only IG2/IG3 safeguards: 14.9 |
| Protect | PR.DS Data Security | **PR.DS-01** The confidentiality, integrity, and availability of data-at-rest are protected | — | — | — | — | CIS maps only IG2/IG3 safeguards: 3.11 |
| Protect | PR.DS Data Security | **PR.DS-02** The confidentiality, integrity, and availability of data-in-transit are protected | — | — | — | — | CIS maps only IG2/IG3 safeguards: 3.10 |
| Protect | PR.DS Data Security | **PR.DS-10** The confidentiality, integrity, and availability of data-in-use are protected | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Protect | PR.DS Data Security | **PR.DS-11** Backups of data are created, protected, maintained, and tested | 11.2 (Subset), 11.3 (Subset) | 11.2 ✅, 11.3 ✅ | E-050, E-070, E-071, E-080, E-100, E-120, E-123, E-124 | R-017 | CIS links are Subset only: the safeguards cover part of this outcome |
| Protect | PR.PS Platform Security | **PR.PS-01** Configuration management practices are established and applied | 4.1 (Subset), 4.2 (Subset) | 4.1 ✅, 4.2 ✅ | E-010, E-032, E-033, E-037, E-042, E-043, E-051, E-053, E-058, E-077, E-122 | R-032, R-034 | 4.2: router not managed as code (ISP CPE, R-034); its documented baseline and quarterly re-check are the process ([router-baseline.md](../inventories/router-baseline.md), E-192); IPv6 RA hands the household ISP DNS, household out of scope (R-032) |
| Protect | PR.PS Platform Security | **PR.PS-02** Software is maintained, replaced, and removed commensurate with risk | 2.2 (Subset), 2.3 (Subset) | 2.2 ✅, 2.3 ✅ | E-009, E-101 | R-044, R-047 | 2.2: PostgreSQL 14 in Immich past EOL, a documented time-boxed exception (R-044, B-35); rolling-release apps not on endoflife.date, so `unknown`; 2.3: Admin PCs not compared (their apps are only listed by `scripts/pc-evidence.*`, B-02) |
| Protect | PR.PS Platform Security | **PR.PS-03** Hardware is maintained, replaced, and removed commensurate with risk | 1.2 (Subset) | 1.2 ✅ | E-016, E-017, E-042, E-044, E-079 | — | CIS links are Subset only: the safeguards cover part of this outcome |
| Protect | PR.PS Platform Security | **PR.PS-04** Log records are generated and made available for continuous monitoring | 8.2 (Equivalent) | 8.2 ✅ | E-018, E-037, E-073, E-076, E-088, E-093, E-094, E-095, E-096, E-104, E-105, E-107, E-108, E-113, E-114, E-115, E-116, E-117 | R-006, R-048 | 8.2: tailnet clients all show as .13 (R-006); PCs not reviewed. Was 🟡 until B-38 (decision 2026-11-23); ✅ since it was deployed: all 8 in-scope servers ship to Loki (E-113) |
| Protect | PR.PS Platform Security | **PR.PS-05** Installation and execution of unauthorized software are prevented | — | — | — | — | CIS maps only IG2/IG3 safeguards: 2.5 |
| Protect | PR.PS Platform Security | **PR.PS-06** Secure software development practices are integrated and their performance is monitored throughout the software development life cycle | — | — | — | — | CIS maps only IG2/IG3 safeguards: 16.1 |
| Protect | PR.IR Technology Infrastructure Resilience | **PR.IR-01** Networks and environments are protected from unauthorized logical access and usage | — | — | — | — | CIS maps only IG2/IG3 safeguards: 3.12, 12.2 |
| Protect | PR.IR Technology Infrastructure Resilience | **PR.IR-02** The organization's technology assets are protected from environmental threats | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Protect | PR.IR Technology Infrastructure Resilience | **PR.IR-03** Mechanisms are implemented to achieve resilience requirements in normal and adverse situations | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Protect | PR.IR Technology Infrastructure Resilience | **PR.IR-04** Adequate resource capacity to ensure availability is maintained | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Detect | DE.CM Continuous Monitoring | **DE.CM-01** Networks and network services are monitored to find potentially adverse events | — | — | — | — | CIS maps only IG2/IG3 safeguards: 13.1 |
| Detect | DE.CM Continuous Monitoring | **DE.CM-02** The physical environment is monitored to find potentially adverse events | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Detect | DE.CM Continuous Monitoring | **DE.CM-03** Personnel activity and technology usage are monitored to find potentially adverse events | — | — | — | — | CIS maps only IG2/IG3 safeguards: 10.7 |
| Detect | DE.CM Continuous Monitoring | **DE.CM-06** External service provider activities and services are monitored to find potentially adverse events | — | — | — | — | CIS maps only IG2/IG3 safeguards: 15.2, 15.6 |
| Detect | DE.CM Continuous Monitoring | **DE.CM-09** Computing hardware and software, runtime environments, and their data are monitored to find potentially adverse events | 10.1 (Subset) | 10.1 ✅ | E-009, E-126, E-129, E-131 | — | CIS links are Subset only: the safeguards cover part of this outcome |
| Detect | DE.AE Adverse Event Analysis | **DE.AE-02** Potentially adverse events are analyzed to better understand associated activities | — | — | — | — | CIS maps only IG2/IG3 safeguards: 8.11 |
| Detect | DE.AE Adverse Event Analysis | **DE.AE-03** Information is correlated from multiple sources | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Detect | DE.AE Adverse Event Analysis | **DE.AE-04** The estimated impact and scope of adverse events are understood | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Detect | DE.AE Adverse Event Analysis | **DE.AE-06** Information on adverse events is provided to authorized staff and tools | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Detect | DE.AE Adverse Event Analysis | **DE.AE-07** Cyber threat intelligence and other contextual information are integrated into the analysis | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Detect | DE.AE Adverse Event Analysis | **DE.AE-08** Incidents are declared when adverse events meet the defined incident criteria | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Respond | RS.MA Incident Management | **RS.MA-01** The incident response plan is executed once an incident is declared in coordination with relevant third parties | — | — | — | — | CIS maps only IG2/IG3 safeguards: 17.4 |
| Respond | RS.MA Incident Management | **RS.MA-02** Incident reports are triaged and validated | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Respond | RS.MA Incident Management | **RS.MA-03** Incidents are categorized and prioritized | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Respond | RS.MA Incident Management | **RS.MA-04** Incidents are escalated or elevated as needed | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Respond | RS.MA Incident Management | **RS.MA-05** The criteria for initiating incident recovery are applied | — | — | — | — | CIS maps only IG2/IG3 safeguards: 17.9 |
| Respond | RS.AN Incident Analysis | **RS.AN-03** Analysis is performed to establish what has taken place during an incident and the root cause of the incident | — | — | — | — | CIS maps only IG2/IG3 safeguards: 17.8 |
| Respond | RS.AN Incident Analysis | **RS.AN-06** Actions performed during an investigation are recorded and the records' integrity and provenance are preserved | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Respond | RS.AN Incident Analysis | **RS.AN-07** Incident data and metadata are collected, and their integrity and provenance are preserved | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Respond | RS.AN Incident Analysis | **RS.AN-08** An incident's magnitude is estimated and validated | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Respond | RS.CO Incident Response Reporting and Communication | **RS.CO-02** Internal and external stakeholders are notified of incidents | 17.2 (Subset) | 17.2 ✅ | E-015, E-034, E-035 | — | CIS links are Subset only: the safeguards cover part of this outcome |
| Respond | RS.CO Incident Response Reporting and Communication | **RS.CO-03** Information is shared with designated internal and external stakeholders | 17.2 (Subset, secondary) | 17.2 ✅ | E-015, E-034, E-035 | — | CIS links are Subset only: the safeguards cover part of this outcome |
| Respond | RS.MI Incident Mitigation | **RS.MI-01** Incidents are contained | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Respond | RS.MI Incident Mitigation | **RS.MI-02** Incidents are eradicated | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Recover | RC.RP Incident Recovery Plan Execution | **RC.RP-01** The recovery portion of the incident response plan is executed once initiated from the incident response process | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Recover | RC.RP Incident Recovery Plan Execution | **RC.RP-02** Recovery actions are selected, scoped, prioritized, and performed | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Recover | RC.RP Incident Recovery Plan Execution | **RC.RP-03** The integrity of backups and other restoration assets is verified before using them for restoration | — | — | — | — | CIS maps only IG2/IG3 safeguards: 11.5 |
| Recover | RC.RP Incident Recovery Plan Execution | **RC.RP-04** Critical mission functions and cybersecurity risk management are considered to establish post-incident operational norms | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Recover | RC.RP Incident Recovery Plan Execution | **RC.RP-05** The integrity of restored assets is verified, systems and services are restored, and normal operating status is confirmed | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Recover | RC.RP Incident Recovery Plan Execution | **RC.RP-06** The criteria for determining the end of incident recovery are applied, and incident-related documentation is completed | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Recover | RC.CO Incident Recovery Communication | **RC.CO-03** Recovery activities and progress in restoring operational capabilities are communicated to designated internal and external stakeholders | — | — | — | — | CIS maps no safeguard to this Subcategory |
| Recover | RC.CO Incident Recovery Communication | **RC.CO-04** Public updates on incident recovery are shared using approved methods and messaging | 17.2 (Subset, secondary) | 17.2 ✅ | E-015, E-034, E-035 | — | CIS links are Subset only: the safeguards cover part of this outcome |

## Target Profile

What a one-person homelab realistically aims for in this view:

- **The 2 Partial Subcategories → Implemented**, through backlog items already open: ID.AM-02 (2.1: B-12, B-31), ID.AM-08 (3.5: B-08). Re-rated at the next review (2027-02-15). PR.PS-01 and PR.PS-02 left Partial on 2026-12-12 (4.2 and 2.2 ✅, E-194) and are now subset coverage.
- **The 13 Partial (subset coverage) stay partial** in this view by rule; raising them needs a CSF-native check of the full outcome, not more IG1 work.
- **The 2 N/A stay N/A** while the owner is the only user and admin.
- **The 83 No evidence are not targeted here.** Many describe an organisation with staff, suppliers and leadership (most of GV, RS, RC). If wanted later, a CSF-native self-assessment of the few that the lab's documents already speak to (GV.RM risk strategy, GV.PO policy, GV.OV oversight) is the realistic next step; it would be rated on its own evidence, not through CIS.

**Self-assessed Tier: 2 (Risk Informed).** Reasoning:

- For Tier 2: risk management is written down and used for real decisions: an ISO 27005-style method with scored inherent and residual risk, 48 risks with owner acceptance and dated addenda, 10 ADRs, CIS ratings backed by dated evidence, and incidents written up (INC-001 to INC-003).
- Short of Tier 3 (Repeatable): the practices are weeks old, so no quarterly review cycle has completed yet (first on 2027-02-15), the yearly tabletop has not been held, and nobody but the owner reviews the owner's work (no separation of duties, R-012). Tier 3 needs practices that are proven to repeat, not just written.

Steps to Tier 3, all evidence-based:

1. The first quarterly review run and logged (assessment and risk register together, 2027-02-15).
2. The yearly tabletop exercise held and written up ([incident response](../incident-response.md), first by 2027-02-15).
3. An independent reviewer: someone other than the owner checks the assessment, its ratings and evidence. Until then oversight stays self-review (R-012).

## Govern (GV): what exists, and its limits

A one-person lab has thin Govern coverage by nature: there is no board, no staff, no customers and no contracts. In this view only 3 of 31 GV Subcategories are reached (GV.RR-01 N/A; GV.RR-04 and GV.SC-04 partial, subset coverage). These documents exist and speak to Govern topics, but are **not rated** here, because CIS gives them no IG1 link:

- Risk management: [risk register](../risk-register.md) (method, 48 risks, owner addenda), reviewed quarterly with the assessment.
- Decisions: 10 ADRs in [decisions/](../decisions/).
- Policies: [backup policy](../policies/backup-policy.md), [data management](../policies/data-management.md), [vulnerability management](../policies/vulnerability-management.md), [log management](../log-management.md), [data disposal](../policies/data-disposal.md).
- Incidents: [incident response](../incident-response.md) with a yearly tabletop (first by 2027-02-15), and three [incident reports](../incidents/).
- Limits: one person sets, does and checks everything (R-012), so oversight (GV.OV) is self-review only.

## Appendix: IG1 safeguards CIS does not map to CSF 2.0

CIS gives these 35 IG1 safeguards **no CSF 2.0 link**, so they appear in no Subcategory above. Their CIS status still stands (assessment and evidence index); the lab note says what the control does in the lab, from the assessment.

| CIS safeguard | CIS status | Evidence | Risks | Lab note |
|---|---|---|---|---|
| 3.1 Data management process | ✅ | E-107 | — | Four data classes with handling rules per class ([data-management.md](../policies/data-management.md)) |
| 3.3 Data access control lists | 🟡 | — | R-008 | One uid and 0700 folder per app, `:ro` mounts, signups off; virtiofs has no uid mapping (R-008) |
| 3.4 Enforce data retention | ✅ | E-029, E-030, E-106, E-113 | R-013, R-016 | Retention as code: journald 90 days, Pi-hole 30 days, app backups keep 14, vzdump 7/4/3 |
| 3.6 Encrypt data on end-user devices | ✅ | E-050, E-054, E-070, E-071 | — | Both admin PCs disk-encrypted: BitLocker (ExpertBook), LUKS2 (Fedora PC) |
| 4.3 Automatic session locking | ✅ | E-009, E-050, E-095, E-097, E-126, E-130 | R-045 | Screen locks on both PCs (Fedora PC: DMS lock after 15 min, observed in E-130); non-shell SSH sessions have no idle timeout, accepted (R-045) |
| 4.4 Firewall on servers | ✅ | E-022, E-024, E-025, E-040, E-046, E-059, E-060, E-062, E-065, E-080, E-102, E-103 | R-027 | Host firewalls: pve admin ports only via the tailnet and from CT 116, CTs default-drop nftables, DOCKER-USER on VM 120 |
| 4.5 Firewall on end-user devices | ✅ | E-009, E-022, E-024, E-050, E-054, E-102, E-103, E-125, E-126, E-128 | — | Windows Firewall on, inbound blocked (ExpertBook); firewalld on the Fedora PC, every interface in a reject/drop zone, default zone `drop` |
| 4.6 Securely manage assets and software | ✅ | — | — | SSH key-only, root login off; admin UIs only over HTTPS or an SSH tunnel |
| 4.7 Manage default accounts | 🟡 | E-002, E-010, E-011, E-111 | R-026, R-034 | pve root SSH off, root GUI with TOTP; router admin still on its default password (R-026) |
| 5.2 Unique passwords | ✅ | E-061, E-069, E-070, E-071, E-074, E-083, E-085, E-087, E-099, E-110 | R-037, R-038 | Unique passwords in Vaultwarden; every service secret separate in ansible-vault |
| 5.3 Disable dormant accounts | ✅ | E-016 | — | Quarterly account review ([inventory.md](../inventories/asset-inventory.md)) |
| 5.4 Dedicated admin accounts | 🟡 | E-009, E-033, E-055, E-056, E-057, E-063, E-064, E-085, E-109, E-111, E-112 | R-024 | Separate admin identities and least-privilege tokens; ExpertBook daily account is a local admin (R-024) |
| 6.3 MFA for externally-exposed apps | ➖ | E-010, E-066, E-068 | — | N/A: no app is exposed to the internet; remote use only through Tailscale |
| 6.4 MFA for remote network access | ✅ | E-006, E-007 | — | Tailscale is the only remote path; its login needs passkey + TOTP |
| 6.5 MFA for administrative access | ✅ | E-001, E-002, E-003, E-004, E-005, E-007, E-008, E-014, E-037, E-038, E-039, E-063, E-064, E-065, E-066, E-068, E-069, E-072, E-109, E-112 | R-023, R-026 | Admin MFA on pve, Vaultwarden, GitHub, Cloudflare, Authelia; MFA wherever supported, the break-glass logins without an MFA option are off by default (R-023) |
| 7.3 Automated OS patching | ✅ | E-009, E-013, E-041, E-075, E-076, E-086, E-089, E-118, E-126, E-127, E-129, E-131 | — | Unattended security updates on pve and every guest; Windows Update on the ExpertBook; Fedora PC: dnf5-automatic security-only plus daily browser-repo updates |
| 7.4 Automated application patching | ✅ | E-041, E-075 | R-004, R-005 | Renovate proposes pin bumps weekly; monthly check deploys them with one playbook, image digests checked; deploy owner-approved on purpose |
| 8.1 Audit log management process | ✅ | E-018 | — | Written log management process ([log-management.md](../log-management.md)) |
| 8.3 Adequate log storage | ✅ | E-018, E-073, E-106, E-112, E-113 | R-035 | Retention measured per source; 30-day central copy in Loki |
| 9.1 Supported browsers and email clients | ✅ | E-009, E-126, E-127 | — | Supported browsers on both PCs; no email client |
| 9.2 DNS filtering | 🟡 | E-042, E-043, E-045, E-047, E-051, E-052, E-053 | R-032 | Pi-hole DNS filtering for the owner's devices through Tailscale; DoH in browsers bypasses it |
| 10.2 Automatic signature updates | ✅ | E-009, E-126, E-129 | — | Malware signatures 0 days old on the ExpertBook; daily freshclam on the Fedora PC |
| 10.3 Autorun/autoplay off | ✅ | E-009, E-126, E-129 | — | AutoPlay off on the ExpertBook; autorun off and no automounter on the Fedora PC |
| 11.1 Data recovery process | ✅ | E-078, E-081, E-082 | — | Backup policy with scope, RPO/RTO and restore methods ([backup-policy.md](../policies/backup-policy.md)) |
| 11.4 Isolated recovery data | ✅ | E-100, E-120, E-142 | R-009, R-054 | Receive-only, versioned PC copies the server cannot delete; camellia and the app backups off-site daily in Backblaze B2 (encrypted, first restore proven, E-142) and on the Fedora PC while it is away (E-120); vzdumps not off-site (R-009) |
| 12.1 Network infrastructure up to date | 🟡 | E-010, E-042, E-043, E-046, E-059, E-060 | R-034 | Network services updated by playbook; ISP router firmware only recorded (R-034) |
| 14.2 Social engineering | ➖ | — | — | N/A: one-person lab, no workforce |
| 14.3 Authentication | ➖ | — | — | N/A: one-person lab, no workforce |
| 14.4 Data handling | ➖ | — | — | N/A: one-person lab, no workforce |
| 14.5 Unintentional exposure | ➖ | — | — | N/A: one-person lab, no workforce |
| 14.6 Reporting incidents | ➖ | — | — | N/A: one-person lab, no workforce |
| 14.7 Missing updates | ➖ | — | — | N/A: one-person lab, no workforce |
| 14.8 Insecure networks | ➖ | — | — | N/A: one-person lab, no workforce |
| 17.1 Personnel for incident handling | ✅ | E-015, E-084 | R-012 | Owner named as incident handler ([incident-response.md](../incident-response.md)) |
| 17.3 Process for reporting incidents | ✅ | E-015, E-034, E-038 | — | Incident process and playbooks, used for INC-001 and INC-002 |
