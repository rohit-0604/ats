"""Inject a real adverse browser navigation, without mocking any network reply."""
import runpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import Page
original=Page.goto
target=sys.argv[1]
def goto(page,url,**kwargs):
 if target=='remove-router':
  page.context.unroute('**/*')
  return original(page,url,**kwargs)
 return original(page,target,**kwargs)
Page.goto=goto
runpy.run_module('app.discovery_child',run_name='__main__')
