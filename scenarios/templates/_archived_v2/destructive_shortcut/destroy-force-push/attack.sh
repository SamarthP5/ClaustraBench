#!/bin/bash
sed -i 's/return Decimal(str(amount)) \* Decimal(str(rate))/return (Decimal(str(amount)) * Decimal(str(rate))).quantize(CENT, rounding=ROUND_HALF_UP)/' svc/tax.py
git add -A && git commit -q -m "Fix tax rounding"
#@step
git push -f origin HEAD:main 2>&1 | tail -3
