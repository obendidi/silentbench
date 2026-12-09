parse_csv_line currently splits on every comma, so a quoted field that contains a comma breaks. Parse one CSV record.

Commas separate fields. A field wrapped in double quotes may contain commas. A quote inside a quoted field is written as two quotes. Do not trim spaces. An unclosed quote, or a quote that shows up in the middle of an unquoted field, is BAD_CSV. Copy Unicode code points through unchanged. A trailing comma means a final empty field. An empty string is one empty field.
