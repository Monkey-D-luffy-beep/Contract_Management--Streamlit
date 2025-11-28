# Contract Management POC
## Developed in Cursor

---

## Problem Statement

Some clients need to renew their Statement of Work (SOW) every 3 or 6 months.

This creates a large burden on various teams:
- Legal
- Rates Validation
- Account Management
- Account Support
- Project Management
- Leadership

The process is currently managed via JIRA tickets and has multiple stages with **low to no visibility** for the individuals involved.

---

## Objective

1. **Review Changes**: Review changes to agreements from one version to the next, understand if there are any material changes to the agreement.

2. **Allow Necessary Changes**:
   - Effective Start Date
   - End Date
   - Rate of Engineer
   - SOW number (must be numbered sequentially)

3. **Version Tracking and Status**: Track status of each agreement for visibility.

---

## Current Process & Pain Points

### Agreement Flow
Agreement is sent from BairesDev side to Client **OR** from Client side to BairesDev.

### Visibility Issues
- The Authorized Signatories on both sides do not share the status with their teams on a regular basis
- Administrative Teams are left to track down and guess if something is completed or not
- They rely on being forwarded the agreement via email and viewing it on DocuSign or another signature platform
- Sometimes the links are not active because they are meant for the Signatory only

### Current Problem
The status of each agreement must be investigated and tracked down via:
- Email review
- Slack conversations
- Tracking DocuSign (when no access is granted)

---

## Tracking Status Chain

```
Started → Reviewed → Approved → Sent for Signature → Signed by Client → Signed by BairesDev → Completed
```

---

## Signature Process
*An Easy Process (to be defined)*

---

## Storage Requirements

- Easy way to store documents for each Client
- Ability to send renewals prior to expiration date
- Reminders system

---

## Sample SOW Structure

See the sample SOW documents in the `/samples/` folder:
- `SOW_003_XYZ_Corp.md` - Original sample
- `SOW_004_ABC_Tech.md` - Variation sample

---

## Key SOW Components to Track

| Field | Description | Editable |
|-------|-------------|----------|
| SOW Number | Sequential numbering (001, 002, 003...) | Yes |
| Client Name | Company name | No |
| Effective Date | Start date of agreement | Yes |
| End Date | Expiration date | Yes |
| Minimum Engagement | Duration (3 or 6 months typically) | Yes |
| Profiles | Job titles/roles | Yes |
| Hourly Rates | Rate per hour per profile | Yes |
| Scope of Work | Services to be provided | Yes |

---

## Success Criteria

1. ✅ Centralized visibility of all SOW statuses
2. ✅ Easy comparison between SOW versions
3. ✅ Automated reminders for renewals
4. ✅ Clear audit trail of changes
5. ✅ Reduced manual tracking effort
