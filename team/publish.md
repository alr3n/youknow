# Publish

_Schedule the videos the person approves on Facebook_

The person names the videos they approve.

If that list is empty, show `python yk.py status` and ask which ones. Otherwise run `python yk.py approve <ids>`, then `python yk.py push --dry-run`, show the result, and run `python yk.py push`. Report exactly what Facebook accepted and anything that was held.
