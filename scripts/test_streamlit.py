from pathlib import Path
from streamlit.testing.v1 import AppTest
app=AppTest.from_file(str(Path('streamlit_app.py').resolve()),default_timeout=20).run()
assert not app.exception
assert app.metric[0].value=='29,343' and app.metric[3].value=='−₹21.52'
for i,v in enumerate(['Hyderabad','*','3','control']):
    app.selectbox[i].set_value(v)
app.run()
for group in ['Stores','Hours','Weeks','Economics']:
    app.radio[0].set_value(group).run()
    assert not app.exception
print('Streamlit controls and drill-down passed.')
