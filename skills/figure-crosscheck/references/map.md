# Figure map

```json
{
  "figures": [
    {
      "id": "margin",
      "csv": "metrics.csv",
      "key_column": "metric",
      "key": "gross_margin",
      "value_column": "value",
      "display": "percent",
      "tolerance": "0.05"
    }
  ]
}
```

Use a relative path within the CSV root and an exact key match. `display` defaults to `decimal`. For `percent`, the value in the source is a fraction and the Markdown literal ends in `%`. Tolerance defaults to zero and uses display units, so a tolerance of 0.05 for a percentage is 0.05 percentage points.

Use ordinary decimal strings with an optional sign or correctly grouped comma thousands. Put punctuation or emphasis after the HTML marker. The checker reads plain inline markers and ignores fenced code blocks. Keep markers outside inline code and other HTML comments. A duplicate matching CSV key makes the source ambiguous and fails the check.
