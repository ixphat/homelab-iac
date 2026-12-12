# ISO/IEC 27001:2022 Statement of Applicability (Annex A)

Owner and assessor: Phat. Date: 2026-11-25. Snapshot of the [CIS IG1 self-assessment](../cis-ig1-assessment.md) and the [evidence index](../evidence-index.md) at commit `32c5193`; nothing here is rated on its own. Re-derive it when the assessment changes; next review 2027-02-15. Companion to the [NIST CSF 2.0 profile](nist-csf-2.0-profile.md), same method.

## Method

- **What this is**: a Statement of Applicability (SoA) for all 93 Annex A controls of ISO/IEC 27001:2022 (5 Organizational 37, 6 People 8, 7 Physical 14, 8 Technological 34), with control titles only. It is not a certification claim: the lab has no ISMS in the sense of clauses 4–10 (no defined ISMS scope document, management review or internal audit programme); the risk register, policies and quarterly review are the nearest equivalents.
- **Status source**: CIS, *CIS Controls v8.1 Mapping to ISO/IEC 27001:2022*, published 2024-07-18 (file dated 2024-07-15), from [cisecurity.org](https://www.cisecurity.org/insights/white-papers/cis-controls-v8-1-mapping-to-iso-iec-27001-2022), read 2026-11-23. Licence [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/): cited, not copied into the repo; the safeguard → control pairs and relationship labels below are CIS's, unchanged. Current CIS Controls: <https://www.cisecurity.org/controls/>. Its 56 IG1 safeguards match the assessment 56/56 by ID and title.
- **Only CIS's links are used** (owner decision 2026-11-23, as for the CSF profile). An applicable control with no IG1 link is **No evidence (no IG1 mapping)**, even where the repo has a related document; the justification may name that document, but nothing is rated from it. The status says whether CIS maps only IG2/IG3 safeguards to it or none at all.
- **Roll-up per control**, as in the CSF profile: N/A safeguards (➖) are left out; **Implemented** = every remaining safeguard ✅ and at least one link Equivalent or Superset; **Partial (subset coverage)** = all ✅ but every link Subset; **Partial** = a mix of ✅ and 🟡.
- **Applicability** (owner decisions 2026-11-23):
  - N/A: 5.4, 5.11, 6.1, 6.2, 6.4, 6.5, 6.6 (no workforce, employment or contracts) and 6.3 (CIS 14.x N/A for the same reason).
  - Physical 7.1–7.14 applicable: pve and its disks are in the family home, and none of it is evidenced.
  - Development 8.25–8.31 and 8.33 applicable: the repo is code that changes production, and an AI coding agent writes code (R-028).
  - 5.3 and 5.35 **Not implemented (risk accepted)**: one operator, no second reviewer, accepted in R-012.
- **Source notes**: the CIS file lists 7.10 *Storage media* neither as mapped nor as unmapped; it is treated as having no CIS link. For 5.11, 5.31 and 5.36 the file uses other wording than the Annex A titles; the standard titles are used here.
- **Out of scope** as in the assessment: phones and household devices, third-party SaaS beyond their account security.

## Summary

| Theme | Controls | Applicable | Implemented | Partial | Partial (subset coverage) | Not implemented (risk accepted) | No evidence | N/A |
|---|---|---|---|---|---|---|---|---|
| 5 Organizational | 37 | 35 | 1 | 3 | 8 | 2 | 21 | 2 |
| 6 People | 8 | 2 | 1 | 0 | 1 | 0 | 0 | 6 |
| 7 Physical | 14 | 14 | 0 | 0 | 0 | 0 | 14 | 0 |
| 8 Technological | 34 | 34 | 1 | 5 | 8 | 0 | 20 | 0 |
| **Total** | **93** | **85** | **3** | **8** | **17** | **2** | **55** | **8** |

**Reading the numbers**: of the 85 applicable controls, 28 are rated through an IG1 link (3 implemented, 8 partial, 17 partial by subset coverage), 2 are not implemented with the risk accepted (5.3, 5.35; R-012), and 55 have no evidence: 28 that CIS maps only to IG2/IG3 safeguards and 27 that CIS maps to none, including all 14 physical controls, 8.24 cryptography and 8.32 change management. As in the CSF profile, these are limits of an IG1-based view, not findings that the control is absent.

## Statement of Applicability

| Annex A control | Applicable | Justification | CIS IG1 safeguards (relationship) | Status | Evidence | Risks |
|---|---|---|---|---|---|---|
| 5.1 Policies for information security | Y | Policies exist per topic (backup, data, vulnerability, log management, incident response) | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 5.2 Information security roles and responsibilities | Y | The owner holds every role; roles are named in the incident response doc | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 5.3 Segregation of duties | Y | One operator does every role; no separation is possible (R-012, accepted) | — | Not implemented (risk accepted) | — | R-012 |
| 5.4 Management responsibilities | N | One-person lab: no workforce, no employment or contracts | — | N/A | — | — |
| 5.5 Contact with authorities | Y | Who to contact on an incident is written down (incident response) | 17.2 ✅ (Superset) | Implemented | E-015, E-034, E-035 | — |
| 5.6 Contact with special interest groups | Y | Advisories for the software in use are relevant to patching | 17.2 ✅ | Partial (subset coverage) | E-015, E-034, E-035 | — |
| 5.7 Threat intelligence | Y | Threats to the software and services in use are relevant to risk decisions | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 5.8 Information security in project management | Y | Changes are planned as backlog items and ADRs | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 5.9 Inventory of information and other associated assets | Y | Servers, PCs, accounts and data are inventoried | 1.1 ✅, 2.1 🟡, 3.1 ✅, 3.2 ✅ | Partial | E-016, E-017, E-036, E-044, E-067, E-079, E-090, E-098, E-100, E-101, E-107, E-121 | R-031 |
| 5.10 Acceptable use of information and other associated assets | Y | Data classes and their handling are written down | 3.1 ✅, 3.3 🟡, 3.5 ✅, 14.4 ➖ | Partial | E-029, E-030, E-107, E-121, E-196 | R-008 |
| 5.11 Return of assets | N | One-person lab: no workforce, no employment or contracts | — | N/A | — | — |
| 5.12 Classification of information | Y | Data is classified in four classes (data management) | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 5.13 Labelling of information | Y | Follows from the data classes | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 5.14 Information transfer | Y | Data moves between hosts, PCs and off-site copies | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 5.15 Access control | Y | Access to every host and app is restricted | 3.3 🟡, 5.4 🟡, 6.1 ✅, 6.3 ➖ | Partial | E-009, E-010, E-016, E-033, E-055, E-056, E-057, E-063, E-064, E-066, E-068, E-085, E-109, E-111, E-112, E-126 | R-008, R-024 |
| 5.16 Identity management | Y | Identities for the owner, services and tokens are managed | 5.1 ✅, 6.1 ✅, 6.2 ✅ | Partial (subset coverage) | E-016, E-035 | — |
| 5.17 Authentication information | Y | Passwords, keys and tokens are held in vaults | 5.2 ✅ | Partial (subset coverage) | E-061, E-069, E-070, E-071, E-074, E-083, E-085, E-087, E-099, E-110 | R-037, R-038 |
| 5.18 Access rights | Y | Access is granted and revoked by a written process | 6.1 ✅, 6.2 ✅ | Partial (subset coverage) | E-016, E-035 | — |
| 5.19 Information security in supplier relationships | Y | The lab depends on suppliers (ISP, Cloudflare, Tailscale, GitHub, image registries) | 15.1 ✅ | Partial (subset coverage) | — | — |
| 5.20 Addressing information security within supplier agreements | Y | Supplier terms are accepted, not negotiated; still applicable | 17.2 ✅ | Partial (subset coverage) | E-015, E-034, E-035 | — |
| 5.21 Managing information security in the ICT supply chain | Y | Images, packages and binaries come from third parties | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 5.22 Monitoring, review and change management of supplier services | Y | Supplier services and their changes affect the lab | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 5.23 Information security for use of cloud services | Y | Cloud services are used (Tailscale, Cloudflare, GitHub, healthchecks.io) | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 5.24 Information security incident management planning and preparation | Y | Incident response is planned (incident response doc) | 17.1 ✅, 17.2 ✅ | Partial (subset coverage) | E-015, E-034, E-035, E-084 | R-012 |
| 5.25 Assessment and decision on information security events | Y | Alerts and events need triage | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 5.26 Response to information security incidents | Y | Incidents happen and are handled (INC-001 to INC-003) | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 5.27 Learning from information security incidents | Y | Incident reports list corrective actions | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 5.28 Collection of evidence | Y | Evidence is kept for incidents and changes | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 5.29 Information security during disruption | Y | Services must stay secure while degraded or restored | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 5.30 ICT readiness for business continuity | Y | Backups and restore methods exist for continuity | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 5.31 Legal, statutory, regulatory and contractual requirements | Y | Legal and contractual requirements (supplier terms, personal data) may apply | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 5.32 Intellectual property rights | Y | Software licences of the tools in use apply | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 5.33 Protection of records | Y | Records (evidence, logs, backups) are kept with retention | 3.4 ✅ | Partial (subset coverage) | E-029, E-030, E-106, E-113 | R-013, R-016 |
| 5.34 Privacy and protection of PII | Y | Family photos and personal finances are stored | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 5.35 Independent review of information security | Y | Nobody but the owner reviews the lab (R-012, accepted) | — | Not implemented (risk accepted) | — | R-012 |
| 5.36 Compliance with policies, rules and standards for information security | Y | Own policies and CIS ratings have a quarterly review | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 5.37 Documented operating procedures | Y | Runbooks exist for recurring operations | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 6.1 Screening | N | One-person lab: no workforce, no employment or contracts | — | N/A | — | — |
| 6.2 Terms and conditions of employment | N | One-person lab: no workforce, no employment or contracts | — | N/A | — | — |
| 6.3 Information security awareness, education and training | N | One-person lab, no workforce (CIS 14.1–14.8 N/A) | 14.1 ➖, 14.5 ➖, 14.6 ➖, 14.7 ➖, 14.8 ➖ | N/A | — | — |
| 6.4 Disciplinary process | N | One-person lab: no workforce, no employment or contracts | — | N/A | — | — |
| 6.5 Responsibilities after termination or change of employment | N | One-person lab: no workforce, no employment or contracts (account revocation itself is CIS 6.2) | 6.2 ✅ | N/A | E-016, E-035 | — |
| 6.6 Confidentiality or non-disclosure agreements | N | One-person lab: no workforce, no employment or contracts | — | N/A | — | — |
| 6.7 Remote working | Y | The owner administers the lab remotely over the tailnet | 3.6 ✅, 4.5 ✅, 6.4 ✅ | Partial (subset coverage) | E-006, E-007, E-009, E-022, E-024, E-050, E-054, E-070, E-071, E-102, E-103, E-125, E-126, E-128 | — |
| 6.8 Information security event reporting | Y | Events reach the owner through alerts | 14.6 ➖, 17.3 ✅ (Equivalent) | Implemented | E-015, E-034, E-038 | — |
| 7.1 Physical security perimeters | Y | pve and its disks sit in the family home | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 7.2 Physical entry | Y | Entry to the home is the only physical barrier | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 7.3 Securing offices, rooms and facilities | Y | The room holding pve is part of the home | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 7.4 Physical security monitoring | Y | The home has no physical monitoring of the server | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 7.5 Protecting against physical and environmental threats | Y | Heat, power and water threats apply to a home server | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 7.6 Working in secure areas | Y | Work on pve happens in the home | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 7.7 Clear desk and clear screen | Y | Admin PCs and paper secrets copies need protection | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 7.8 Equipment siting and protection | Y | Placement of pve in the home matters | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 7.9 Security of assets off-premises | Y | Admin PCs leave the home; one is off-site | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 7.10 Storage media | Y | Disks hold photos and backups | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 7.11 Supporting utilities | Y | Power and internet outages affect pve | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 7.12 Cabling security | Y | Network and power cabling is in the home | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 7.13 Equipment maintenance | Y | pve hardware needs maintenance (INC-003) | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 7.14 Secure disposal or re-use of equipment | Y | Old disks and PCs must be wiped before reuse | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 8.1 User endpoint devices | Y | Two admin PCs are endpoints with admin access | 3.1 ✅, 3.6 ✅, 4.1 ✅, 4.5 ✅, 9.1 ✅, 10.1 ✅ | Partial (subset coverage) | E-009, E-022, E-024, E-032, E-033, E-037, E-050, E-054, E-058, E-070, E-071, E-077, E-102, E-103, E-107, E-121, E-122, E-125, E-126, E-127, E-128, E-129, E-131 | — |
| 8.2 Privileged access rights | Y | Root, sudo, API tokens and admin GUIs exist | 4.7 🟡, 5.4 🟡, 6.5 ✅ | Partial | E-001, E-002, E-003, E-004, E-005, E-007, E-008, E-009, E-010, E-011, E-014, E-033, E-037, E-038, E-039, E-055, E-056, E-057, E-063, E-064, E-065, E-066, E-068, E-069, E-072, E-085, E-109, E-111, E-112, E-126 | R-023, R-024, R-026, R-034 |
| 8.3 Information access restriction | Y | Each app restricts who sees its data | 3.3 🟡 | Partial | — | R-008 |
| 8.4 Access to source code | Y | The repo holds all infrastructure code | 3.3 🟡 | Partial | — | R-008 |
| 8.5 Secure authentication | Y | Logins use keys, MFA and SSO | 4.3 ✅ | Partial (subset coverage) | E-009, E-050, E-095, E-097, E-126, E-130 | R-045 |
| 8.6 Capacity management | Y | Disk, RAM and CPU are finite on one host | 8.3 ✅ | Partial (subset coverage) | E-018, E-073, E-106, E-112, E-113 | R-035 |
| 8.7 Protection against malware | Y | PCs and servers face malware | 10.1 ✅, 10.2 ✅, 14.2 ➖ | Partial (subset coverage) | E-009, E-126, E-129, E-131 | — |
| 8.8 Management of technical vulnerabilities | Y | Software has vulnerabilities to triage and patch | 1.1 ✅, 7.1 ✅, 7.2 ✅, 7.3 ✅, 7.4 ✅ | Partial (subset coverage) | E-009, E-012, E-013, E-016, E-017, E-036, E-041, E-044, E-067, E-075, E-076, E-079, E-086, E-089, E-090, E-091, E-118, E-126, E-127, E-129, E-131 | R-004, R-005, R-040, R-041, R-042 |
| 8.9 Configuration management | Y | All configuration is code (OpenTofu, Ansible) | 4.1 ✅, 4.2 ✅, 4.3 ✅, 4.7 🟡 | Partial | E-002, E-009, E-010, E-011, E-032, E-033, E-037, E-042, E-043, E-050, E-051, E-053, E-058, E-077, E-095, E-097, E-111, E-122, E-126, E-130 | R-026, R-032, R-034, R-045 |
| 8.10 Information deletion | Y | Data is deleted on retention and disposal | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 8.11 Data masking | Y | Logs can hold personal data | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 8.12 Data leakage prevention | Y | Secrets and personal data must not leak | 11.3 ✅ | Partial (subset coverage) | E-050, E-070, E-071, E-080 | R-017 |
| 8.13 Information backup | Y | Backups of every guest and app exist | 11.1 ✅, 11.2 ✅, 11.3 ✅, 11.4 ✅ | Partial (subset coverage) | E-050, E-070, E-071, E-078, E-080, E-081, E-082, E-100, E-120, E-123, E-124, E-142 | R-009, R-017, R-054 |
| 8.14 Redundancy of information processing facilities | Y | One host, no redundancy; still applicable | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 8.15 Logging | Y | Logs are collected centrally | 8.1 ✅ (Equivalent), 8.2 ✅ | Implemented | E-018, E-037, E-073, E-076, E-088, E-093, E-094, E-095, E-096, E-104, E-105, E-107, E-108, E-113, E-114, E-115, E-116, E-117 | R-006, R-048 |
| 8.16 Monitoring activities | Y | Hosts, sites and logs are monitored with alerts | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 8.17 Clock synchronization | Y | Log correlation needs synchronized clocks | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 8.18 Use of privileged utility programs | Y | sudo and root tools are in use | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 8.19 Installation of software on operational systems | Y | Software is installed on servers by playbook | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 8.20 Networks security | Y | The LAN and tailnet carry admin traffic | 8.2 ✅ | Partial (subset coverage) | E-018, E-037, E-073, E-076, E-088, E-093, E-094, E-095, E-096, E-104, E-105, E-107, E-108, E-113, E-114, E-115, E-116, E-117 | R-006, R-048 |
| 8.21 Security of network services | Y | DNS, reverse proxy and VPN are network services in use | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 8.22 Segregation of networks | Y | IoT devices share the LAN (R-027) | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 8.23 Web filtering | Y | DNS filtering is used for the owner's devices | 9.2 🟡 | Partial | E-042, E-043, E-045, E-047, E-051, E-052, E-053 | R-032 |
| 8.24 Use of cryptography | Y | TLS, disk and state encryption are in use | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 8.25 Secure development life cycle | Y | The repo is code that changes production | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 8.26 Application security requirements | Y | Apps are configured and exposed through the proxy | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 8.27 Secure system architecture and engineering principles | Y | The lab has a designed architecture (ADRs) | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 8.28 Secure coding | Y | Scripts and IaC are written in-house | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 8.29 Security testing in development and acceptance | Y | CI tests and scans every change | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 8.30 Outsourced development | Y | An AI coding agent writes code (R-028) | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 8.31 Separation of development, test and production environments | Y | There is no separate test environment; still applicable | — | No evidence (no IG1 mapping: CIS maps only IG2/IG3) | — | — |
| 8.32 Change management | Y | Every change goes through git and a check run | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 8.33 Test information | Y | Tests may use data copied from production | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
| 8.34 Protection of information systems during audit testing | Y | Own assessments must not disrupt the hosts | — | No evidence (no IG1 mapping: CIS maps none) | — | — |
