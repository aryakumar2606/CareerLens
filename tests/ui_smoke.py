"""Run with a local API listening on 8000."""
from streamlit.testing.v1 import AppTest

app = AppTest.from_file("../frontend/app.py", default_timeout=30).run()
app.text_area[0].input("Backend Engineer Java Python Docker 2 years")
app.button[0].click().run()
assert not app.exception and not app.error, (app.exception, app.error)
assert len(app.subheader) == 6
print([x.value for x in app.subheader])
