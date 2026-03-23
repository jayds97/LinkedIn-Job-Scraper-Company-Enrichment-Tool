import time
import gspread
from google.oauth2.service_account import Credentials
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from gspread.utils import rowcol_to_a1
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
import json
import hashlib
import os
from os.path import exists
import re

#file path
input_folder = "Linkedin_Profiles"
parent_dir = "/home/justdial/data/input"
path = os.path.join(parent_dir, input_folder) 
if not exists(path):
    os.makedirs(path)
else:
    print("Path Already Exists")
#----Selenium
options = uc.ChromeOptions()
driver = uc.Chrome(version_main=143, options=options)
COOKIES_FILE = "lnkd_cookies.json"
driver.get("https://www.linkedin.com")  # must open LinkedIn domain first

# load cookies from file
with open(COOKIES_FILE, "r") as f:
    cookies = json.load(f)

for cookie in cookies:
    # Selenium requires at least name + value
    cookie_dict = {
        "name": cookie.get("name"),
        "value": cookie.get("value"),
        "domain": ".linkedin.com",  # force LinkedIn domain
    }
    driver.add_cookie(cookie_dict)

# refresh to apply cookies
driver.refresh()
time.sleep(5)

print("✅ Logged in with cookies!")
# -------- GOOGLE SHEETS AUTH --------
creds = Credentials.from_service_account_file(
    "service_account.json",
    scopes=[
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
)

client = gspread.authorize(creds)
sheet = client.open("Cold_Email_data").worksheet("Sheet1")

#---
def safe_filename(name):
    return re.sub(r'[\\/*?:"<>|&=+%]', '_', name)
def unique_filename_from_url(url):
    return hashlib.md5(url.encode('utf-8')).hexdigest()


# -------- ENSURE COLUMNS --------
header = sheet.row_values(1)

def ensure(col):
    if col not in header:
        sheet.update_cell(1, len(header) + 1, col)
        header.append(col)

ensure("Current_Company")
ensure("Finished_Log")

header = sheet.row_values(1)

profile_col = header.index("Profile_URL") + 1
company_col = header.index("Current_Company") + 1
finished_col = header.index("Finished_Log") + 1

# -------- READ DATA --------
rows = sheet.get_all_values()[1:]
for i, row in enumerate(rows, start=2):
    if row[finished_col - 1].strip().upper() == "DONE":
        continue
    url = row[profile_col - 1].strip()
    if not url:
        continue
    page_path = safe_filename(url)
    page_path = unique_filename_from_url(page_path)
    page_path = page_path.replace('/','_').replace(':','_').replace('.','').replace('?','').replace('%','')
    
    file_path = '/home/justdial/data/input/'+str(input_folder)+'/'+str(page_path)+'.html'
    if exists(file_path):
        print('present')
    else:
        print(f"Processing row {i}")
        
        driver.get(url)
        time.sleep(10)

        scroll_pause_time = 2
        screen_height = driver.execute_script("return window.screen.height;")
        j = 1
        while True:
            driver.execute_script(f"window.scrollTo(0, {screen_height * j});")
            j += 1
            time.sleep(scroll_pause_time)
            new_height = driver.execute_script("return document.body.scrollHeight")
            if (screen_height * j) > new_height:
                next_page_data = driver.page_source
                break
        with open(file_path,'w') as f:
            f.write(driver.page_source)

    with open(file_path, "r") as HTMLFile:
        pfpage = HTMLFile.read()
    pfpage = re.sub(r'\n',' ',str(pfpage))
    pfpage = re.sub(r'<!--(.*?)-->','',str(pfpage))
    try:
        current_comp = re.findall(r'class="t-14 t-normal">\s*<span aria-hidden="true">\s*(.*?)\s*<',str(pfpage))[0]
        current_comp = re.sub('Full-time','',str(current_comp))
        current_comp = re.sub('·','',str(current_comp))
        current_comp = re.sub('Internship','',str(current_comp))
        current_comp = re.sub('Part-time','',str(current_comp))
        current_comp = re.sub(r"\b\d+\s*yrs?(?:\s*\d+\s*mos?)?\b|\b\d+\s*mos?\b","",str(current_comp))
    except:
        current_comp =""

    sheet.batch_update([
            {"range": rowcol_to_a1(i, company_col), "values": [[current_comp]]},
            {"range": rowcol_to_a1(i, finished_col), "values": [["DONE"]]}
        ])

    print("Done")
    
        

