# Danmarks Statistik API - Tool Documentation

## Overview

The Danmarks Statistik (Statistics Denmark) API provides programmatic access to all published statistics in the Danish national statistics database. Data is free to use (CC 4.0 BY license) for both commercial and non-commercial purposes.

**Base URL:** `https://api.statbank.dk/v1/`

**Protocol:** HTTPS with TLS 1.2 required

**Request format:** POST with JSON body (UTF-8 encoded)

**Response formats:** JSON, XML, CSV, JSONSTAT, and others

---

## Endpoints

### 1. SUBJECTS - Browse topic hierarchy

Returns the hierarchical structure of statistical topics.

**URL:** `https://api.statbank.dk/v1/subjects`

**Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| lang | string | No | "da" (Danish, default) or "en" (English) |
| format | string | No | "JSON" or "XML" |
| subjects | array | No | Topic IDs to get subtopics for |
| recursive | boolean | No | If true, fetch entire subtree |
| includeTables | boolean | No | If true, include tables in response |

**Example - Get main topics:**
```json
{
  "lang": "da",
  "format": "JSON"
}
```

**Example response:**
```json
[
  {"id": "1", "description": "Borgere"},
  {"id": "2", "description": "Arbejde og indkomst"},
  {"id": "3", "description": "Økonomi"}
]
```

---

### 2. TABLES - Find tables

Returns tables, optionally filtered by topic or recent updates.

**URL:** `https://api.statbank.dk/v1/tables`

**Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| lang | string | No | "da" or "en" |
| format | string | No | "JSON" or "XML" |
| subjects | array | No | Topic IDs to filter by |
| pastdays | integer | No | Only tables updated within N days |
| includeInactive | boolean | No | Include discontinued tables |

**Example - Tables updated last 7 days:**
```json
{
  "lang": "da",
  "format": "JSON",
  "pastdays": 7
}
```

**Example - Tables under topic "1" (Borgere):**
```json
{
  "lang": "da",
  "format": "JSON",
  "subjects": ["1"]
}
```

---

### 3. TABLEINFO - Get table metadata

Returns detailed metadata for a specific table, including all variables and their valid values. **This must be called before fetching data to discover valid variable codes.**

**URL:** `https://api.statbank.dk/v1/tableinfo`

**Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| table | string | **Yes** | Table ID (e.g., "FOLK1A") |
| lang | string | No | "da" or "en" |
| format | string | No | "JSON" or "XML" |

**Example:**
```json
{
  "table": "FOLK1A",
  "lang": "da",
  "format": "JSON"
}
```

**Example response (simplified):**
```json
{
  "id": "FOLK1A",
  "text": "Befolkningen den 1. i kvartalet",
  "variables": [
    {
      "id": "OMRÅDE",
      "text": "område",
      "values": [
        {"id": "000", "text": "Hele landet"},
        {"id": "084", "text": "Region Hovedstaden"}
      ]
    },
    {
      "id": "KØN",
      "text": "køn",
      "values": [
        {"id": "TOT", "text": "I alt"},
        {"id": "1", "text": "Mænd"},
        {"id": "2", "text": "Kvinder"}
      ]
    },
    {
      "id": "Tid",
      "text": "tid",
      "values": [
        {"id": "2025K4", "text": "2025K4"}
      ]
    }
  ]
}
```

---

### 4. DATA - Fetch data

Returns actual data from a table.

**URL:** `https://api.statbank.dk/v1/data`

**Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| table | string | **Yes** | Table ID |
| format | string | **Yes** | Output format (see below) |
| lang | string | No | "da" or "en" |
| variables | array | No* | Variable selections (see below) |
| valuePresentation | string | No | "Default", "Code", "Value", "CodeAndValue" |
| timeOrder | string | No | "Ascending" or "Descending" |

*Some tables require explicit values for certain variables - they cannot be auto-eliminated.

**Data formats:**
- `CSV` - Semicolon-separated (recommended for simplicity)
- `JSONSTAT` - JSON-stat format
- `BULK` - Streaming format for large extracts (no cell limit)
- `XLSX` - Excel
- `PX` - PC-Axis

**Cell limit:** 1,000,000 cells for non-streaming formats.

---

## Variable Selection Syntax

### Basic selection
```json
{
  "variables": [
    {"code": "KØN", "values": ["1", "2"]},
    {"code": "TID", "values": ["2024K1"]}
  ]
}
```

### Wildcards
- `"*"` - All values
- `"*K1"` - All values ending with "K1"

### Time period shortcuts
| Syntax | Meaning |
|--------|---------|
| `(1)` | Latest period |
| `(2)` | Second latest period |
| `(-n+4)` | Latest 4 periods |
| `(-n+12)` | Latest 12 periods |
| `>=2023K1<=2024K4` | Range from 2023K1 to 2024K4 |

### Variable elimination
If you don't specify a variable, the API will attempt to eliminate it (aggregate to total). However, **some variables cannot be eliminated** and will cause a 400 error if not specified. Always use `tableinfo` first to understand the table structure.

---

## Common Tables Reference

### Population
| Table | Description | Key variables |
|-------|-------------|---------------|
| FOLK1A | Population by quarter | OMRÅDE, KØN, ALDER, CIVILSTAND, TID |
| FOLK1AM | Population by month | Same as FOLK1A |
| BY1 | Population by city/area | BYER, ALDER, KØN, TID |

### Economy
| Table | Description | Key variables |
|-------|-------------|---------------|
| NAN1 | GDP and national accounts | TRANSAKT, PRISENHED, TID |
| PRIS111 | Consumer price index | VAREGR, ENHED, TID |

### Labor market
| Table | Description | Key variables |
|-------|-------------|---------------|
| AUL01 | Unemployment | OMRÅDE, YDELSESTYPE, AKASSE, ALDER, KØN, TID |

---

## Working Examples

### Example 1: Total population (latest quarter)
```json
{
  "table": "FOLK1A",
  "format": "CSV",
  "lang": "da",
  "variables": [
    {"code": "TID", "values": ["(1)"]}
  ]
}
```
**Response:**
```
TID;INDHOLD
2025K4;6019866
```

### Example 2: Population by gender
```json
{
  "table": "FOLK1A",
  "format": "CSV",
  "lang": "da",
  "variables": [
    {"code": "KØN", "values": ["*"]},
    {"code": "TID", "values": ["(1)"]}
  ]
}
```
**Response:**
```
KØN;TID;INDHOLD
I alt;2025K4;6019866
Mænd;2025K4;2992365
Kvinder;2025K4;3027501
```

### Example 3: Population by region
```json
{
  "table": "FOLK1A",
  "format": "CSV",
  "lang": "da",
  "variables": [
    {"code": "OMRÅDE", "values": ["081", "082", "083", "084", "085"]},
    {"code": "TID", "values": ["(1)"]}
  ]
}
```
**Response:**
```
OMRÅDE;TID;INDHOLD
Region Nordjylland;2025K4;593152
Region Midtjylland;2025K4;1380787
Region Syddanmark;2025K4;1242838
Region Hovedstaden;2025K4;1946302
Region Sjælland;2025K4;856787
```

### Example 4: Population trend (last 6 quarters)
```json
{
  "table": "FOLK1A",
  "format": "CSV",
  "lang": "da",
  "variables": [
    {"code": "TID", "values": ["(-n+6)"]}
  ]
}
```

### Example 5: GDP last 5 years
```json
{
  "table": "NAN1",
  "format": "CSV",
  "lang": "da",
  "variables": [
    {"code": "TRANSAKT", "values": ["B1GQK"]},
    {"code": "PRISENHED", "values": ["V_M"]},
    {"code": "TID", "values": ["(-n+5)"]}
  ]
}
```
**Response:**
```
TRANSAKT;PRISENHED;TID;INDHOLD
B.1*g Bruttonationalprodukt, BNP;Løbende priser, (mia. kr.);2020;2326,6
B.1*g Bruttonationalprodukt, BNP;Løbende priser, (mia. kr.);2021;2553,3
B.1*g Bruttonationalprodukt, BNP;Løbende priser, (mia. kr.);2022;2831,3
B.1*g Bruttonationalprodukt, BNP;Løbende priser, (mia. kr.);2023;2787,9
B.1*g Bruttonationalprodukt, BNP;Løbende priser, (mia. kr.);2024;2926,9
```

### Example 6: Inflation rate (last 12 months)
```json
{
  "table": "PRIS111",
  "format": "CSV",
  "lang": "da",
  "variables": [
    {"code": "VAREGR", "values": ["000000"]},
    {"code": "ENHED", "values": ["300"]},
    {"code": "TID", "values": ["(-n+12)"]}
  ]
}
```

### Example 7: Unemployment statistics
```json
{
  "table": "AUL01",
  "format": "CSV",
  "lang": "da",
  "variables": [
    {"code": "OMRÅDE", "values": ["000"]},
    {"code": "YDELSESTYPE", "values": ["TOT"]},
    {"code": "AKASSE", "values": ["TOT"]},
    {"code": "ALDER", "values": ["TOT"]},
    {"code": "KØN", "values": ["TOT"]},
    {"code": "TID", "values": ["(-n+6)"]}
  ]
}
```

### Example 8: English language output
```json
{
  "table": "FOLK1A",
  "format": "CSV",
  "lang": "en",
  "variables": [
    {"code": "KØN", "values": ["*"]},
    {"code": "TID", "values": ["(1)"]}
  ]
}
```
**Response:**
```
KØN;TID;INDHOLD
Total;2025Q4;6019866
Men;2025Q4;2992365
Women;2025Q4;3027501
```

---

## Best Practices for Tool Implementation

1. **Always call `tableinfo` first** to discover valid variable codes before fetching data
2. **Handle UTF-8 encoding** properly - variable codes may contain Danish characters (ø, æ, å)
3. **Specify all required variables** - some tables will return 400 if variables are missing
4. **Use time shortcuts** like `(1)` for latest period or `(-n+12)` for last 12 periods
5. **Use CSV format** for simplest parsing - semicolon-separated, with INDHOLD column for values
6. **Respect cell limits** - use BULK format for extracts over 1 million cells
7. **Cache tableinfo responses** - table structure rarely changes

---

## Error Handling

**HTTP 400 Bad Request** typically means:
- Invalid table name
- Invalid variable code
- Missing required variable values
- Invalid value code for a variable

**Recommended approach:**
1. Call `tableinfo` to get valid codes
2. Ensure all non-eliminable variables have explicit values
3. Use exact codes from `tableinfo` response

---

## Rate Limiting

No explicit rate limits documented, but be reasonable with request frequency. For large data extracts, use streaming formats (BULK, SDMXCOMPACT).
