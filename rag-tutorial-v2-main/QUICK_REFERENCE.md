# QUICK REFERENCE - Copy & Paste Commands

## Location
```
cd "e:\Project\RAG copy\rag-tutorial-v2-main"
```

---

## Commands You'll Use

### Update the Database (After Adding PDFs)
```powershell
python enterprise_populate_database.py
```

### Ask a Question
```powershell
python enterprise_query_handler.py "Your question here"
```

---

## Real Examples (Copy These!)

### Financial Questions
```powershell
python enterprise_query_handler.py "What were the total revenues and expenses?" --user-id "analyst" --department "Finance"
```

### Audit Questions
```powershell
python enterprise_query_handler.py "What audit findings and risks were identified?" --user-id "auditor" --department "Audit"
```

### Tax Questions
```powershell
python enterprise_query_handler.py "What are the tax liabilities and deductions?" --user-id "accountant" --department "Tax"
```

### General Summary
```powershell
python enterprise_query_handler.py "Give me a complete summary of the key points" --user-id "analyst" --department "General"
```

### Specific Numbers
```powershell
python enterprise_query_handler.py "What were the revenue numbers for each quarter?" --user-id "analyst" --department "Finance"
```

---

## Check Your Questions History
```powershell
Get-Content audit_logs/audit_*.jsonl | ConvertFrom-Json | Format-Table
```

---

## Reset Everything (Start Fresh)
```powershell
python enterprise_populate_database.py --reset
```

---

## Check System Status
```powershell
python validate_system.py
```

---

## Folder Locations

| Folder | What's Inside |
|--------|---|
| `data/` | Your PDF files go here |
| `chroma/` | System's memory (don't touch) |
| `audit_logs/` | Records of all your questions |
| `logs/` | System activity logs |

---

## Common Question Templates

### For Finding Numbers
```
"What were the [numbers/amounts/totals] for [item]?"
```
Example: `"What were the revenue totals for 2024?"`

### For Finding Issues
```
"What [problems/issues/risks/findings] were identified?"
```
Example: `"What audit findings were identified?"`

### For Comparisons
```
"Compare [item A] and [item B]"
```
Example: `"Compare revenues between 2023 and 2024"`

### For Summaries
```
"Summarize [topic]"
```
Example: `"Summarize the main audit findings"`

### For Explanations
```
"Explain [topic]"
```
Example: `"Explain the revenue decrease"`

---

## Tips for Better Answers

❌ **Bad**: "What happened?"
✅ **Good**: "What were the financial results for Q1 2024?"

❌ **Bad**: "Tell me about it"
✅ **Good**: "List all expense categories and amounts"

❌ **Bad**: "Is it good?"
✅ **Good**: "Were there any negative audit findings?"

✅ **Be specific** - Ask exact questions
✅ **Use numbers** - Ask for specific data
✅ **Be clear** - Use plain English

---

## Speed

- First time setup: 2-3 minutes
- Adding PDFs: 1-5 minutes (depends on size)
- Getting an answer: 5-15 seconds
- Checking history: 10 seconds

---

That's everything you need! Save this page and refer back to it.
