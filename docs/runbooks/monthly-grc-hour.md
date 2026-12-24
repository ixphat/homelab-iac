# My monthly GRC hour

[Start](ciso-assistant.md#start) CISO Assistant and [import](ciso-assistant.md#import-or-update). Decide in the repo, never in the page.

1. **Which acceptances expire?** Risk, Risk scenarios, search `expires`, then `review 20`. Read the date in the text; skip closed risks.
   - Within 6 weeks: fix the cause, or prepare a new signature in the register.
2. **The SoA as a report.** Compliance, Audits, "Homelab ISO 27001 SoA", Export, SoA builder. Choose the printable report or the Excel workbook.
   - Read it as an auditor: which "not applicable" would you question? Save it outside the repo.
3. **One control, two frameworks.** Pick one ISO control. Compare it with the same subject in the [CSF profile](../compliance/nist-csf-2.0-profile.md).
   - Do both say the same? The CSF is not in the tool yet, so this part is by hand.
4. **The heat map against last month.** Risk, Risk assessments, "Homelab risk register", current risk.
   - Compare it with last month's copy. Which risk moved, and why?
   - Then press Duplicate for next month: name `Register YYYY-MM`, ID `REGISTER-YYYY-MM`. Never keep the ID `HOMELAB-RISKS`: the import stops when two have it.
5. **Audit findings to closure.** Findings are not in the tool yet. Read the open ones in the [audit reports](../audit/).
   - Pick one, and write its next step in the backlog.

Then [stop](ciso-assistant.md#stop). During the trial, note whether 1 and 2 helped: B-131 asks for it.
