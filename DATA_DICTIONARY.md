# Data dictionary

Uploads may be CSV or XLSX. PDF support reads selectable text while preserving layout and joins corresponding campaign-setup and performance tables by row order. Scanned/image PDF pages have no selectable text; the uploader reports their page numbers rather than guessing.

## Campaign performance

Required to identify a campaign: `campaign_name` (aliases include Campaign, Campaign Name). Recognized optional fields:

| Canonical field | Common headers | Meaning |
|---|---|---|
| campaign_id | Campaign ID, ID | Source campaign identifier |
| date | Date, Day, Report Date | Reporting date |
| campaign_name | Campaign, Campaign Name | Source campaign name |
| platform | Channel, Network | Source platform |
| impressions | Impressions | Ad impressions |
| clicks | Clicks, Link Clicks | Ad clicks |
| spend | Spend, Cost, Amount Spent, Cost (₹) | Spend in source currency (dashboard labels source currency) |
| leads | Leads, Conversions, Enquiries | Platform-reported leads/conversions; not CRM-validated leads |
| daily_budget | Daily Budget, Budget | Daily budget for utilization/overspend checks |
| bidding_strategy | Bid Strategy, Bidding Strategy | Current strategy as provided |
| bid_target | Bid, Target, Target CPA, Max CPC | Current numeric bid/target as provided |
| status | Status, Campaign Status | Current campaign status |

Missing numeric values remain missing and are excluded from relevant calculations. A blank or unknown campaign attribution is not assigned to another campaign.

## CRM enquiries

Recognized fields include `phone` (Phone, Mobile, Contact Number), `name` (Name, Full Name), `message` (Enquiry, Query, Comments, Message), `date` (Date, Created At), and `campaign_name` (Campaign, UTM Campaign, Campaign Name). One uploaded source row represents one enquiry; no records are generated. Classification adds `classification`, `interest_level`, `reason`, `evidence`, `confidence`, and `manual_review`.

Indian phone normalization strips formatting and an optional `+91`/`0091` prefix. Duplicate means a valid-looking phone seen in an earlier source row; junk rows are excluded from duplicate detection. Attribution is available only if CRM records have campaign values that match campaign data.
