parse_csv_line splits on every comma, so quoted fields that contain commas break. Make it parse a CSV line properly. Malformed input is BAD_CSV.
