# 🚀 RAG System - Simple Start Guide

## What Does This System Do?

This system lets you **ask questions about your PDF documents** and it gives you answers instantly.

**Example:**
- You have 5 financial PDFs
- You ask: "What were the revenue numbers?"
- System answers: "Revenue was $X million in Q1..."

---

## Simple 3-Step Setup

### ✅ Step 1: One-Time Setup (Do This Once)

Open PowerShell and run:

```powershell
cd "e:\Project\RAG copy\rag-tutorial-v2-main"
```

That's it! System is already installed and ready.

---

### ✅ Step 2: Add Your Documents (If Needed)

1. Copy your PDF files to: `data` folder
2. In PowerShell, run:

```powershell
python enterprise_populate_database.py
```

Wait for it to finish (1-2 minutes for many files)

---

### ✅ Step 3: Ask Questions!

Type this in PowerShell:

```powershell
python enterprise_query_handler.py "What are the key financial numbers?"
```

**Replace** `"What are the key financial numbers?"` with your actual question.

System will answer in seconds!

---

## Real Examples You Can Copy-Paste

### For Accounting/Finance:
```powershell
python enterprise_query_handler.py "What were the total revenues reported?" --user-id "me" --department "Finance"
```

### For Audit:
```powershell
python enterprise_query_handler.py "What audit findings were reported?" --user-id "me" --department "Audit"
```

### For Tax:
```powershell
python enterprise_query_handler.py "What tax issues were identified?" --user-id "me" --department "Tax"
```

### For General Info:
```powershell
python enterprise_query_handler.py "Summarize the main points in these documents" --user-id "me" --department "General"
```

---

## How to Check Your Questions (Audit Trail)

See all your past questions:

```powershell
Get-Content audit_logs/audit_*.jsonl | ConvertFrom-Json | Format-Table timestamp, user_id, query, status
```

---

## Troubleshooting in Simple Terms

### Problem: "No documents found"
**Fix:** Copy PDF files to the `data` folder, then run:
```powershell
python enterprise_populate_database.py
```

### Problem: System says "Connection refused"
**Fix:** Ollama service might not be running. Don't worry - system will still work for existing documents.

### Problem: Takes too long to answer
**Fix:** System is thinking. Wait 10-20 seconds. It's normal.

### Problem: Wrong answer
**Fix:** Try asking a more specific question:
- Instead of: "What happened?"
- Try: "What were the exact revenue numbers in Q1 2024?"

---

## Quick Checklist

Before using:
- ✅ Put PDF files in `data` folder
- ✅ Run: `python enterprise_populate_database.py`
- ✅ Then ask questions using the examples above

---

## That's It!

You now have everything you need. Just:

1. **Add PDFs** → `data` folder
2. **Populate** → `python enterprise_populate_database.py`
3. **Ask** → `python enterprise_query_handler.py "Your question"`
4. **Get Answer** → In seconds!

**Enjoy!** 🎉

---

## Files You're Using

- `data/` - Where you put your PDFs
- `enterprise_query_handler.py` - The brain that answers questions
- `audit_logs/` - Where your questions are saved
- `chroma/` - Where the system stores document information

---

## Need More Help?

- **Start Guide**: `QUICK_START_ENTERPRISE.md`
- **Full Documentation**: `INDEX.md`
- **Business Info**: `IMPLEMENTATION_GUIDE.md`
