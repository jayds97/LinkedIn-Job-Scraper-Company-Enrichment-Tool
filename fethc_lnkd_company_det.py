import json
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import time
import os
from os.path import exists
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from datetime import datetime, timedelta
import re
import gspread
from google.oauth2.service_account import Credentials
from gspread.utils import rowcol_to_a1
from selenium import webdriver
from urllib.parse import urljoin

#===================================================================================
input_folder = "Linkedin_Company_Details_09022026"
#==========================================================================================
parent_dir = "/home/justdial/data/input"
path = os.path.join(parent_dir, input_folder) 
file_exists = exists(path)
if not file_exists :
        os.makedirs(path)
else:
    print("Path Already Exits")

#==========================================================================================
CLEANR = re.compile('<.*?>|&([a-z0-9]+|#[0-9]{1,6}|#x[0-9a-f]{1,6});')
def cleanhtml(raw_html):
    cleantext =re.sub(CLEANR, '', str(raw_html))
    return cleantext
#===========================================================================================

options = uc.ChromeOptions()
driver = uc.Chrome(version_main=144, options=options)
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
driver.get("https://www.linkedin.com/feed")
#Email_Logic--------------------

EMAIL_REGEX = re.compile(
        r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
        re.I
    )

KEYWORDS = [
    "contact", "contact-us", "contactus",
    "about", "about-us", "aboutus",
    "support", "help"
]


def extract_emails(text):
    return set(EMAIL_REGEX.findall(text))


def scrape_site_emails(site_url):
    try:
        driver.get(site_url)
        time.sleep(7)
    except:
        print("This site is not working===>>>>",site_url)
        return "website Error"
    
    scroll_pause_time = 2
    screen_height = driver.execute_script("return window.screen.height;")
    j = 1
    while True:
        driver.execute_script(f"window.scrollTo(0, {screen_height * j});")
        j += 1
        time.sleep(scroll_pause_time)
        new_height = driver.execute_script("return document.body.scrollHeight")
        if (screen_height * j) > new_height:
            break

    emails = set()
    emails |= extract_emails(driver.page_source)

    links = set()

    anchors = driver.find_elements(By.TAG_NAME, "a")
    for a in anchors:
        href = a.get_attribute("href")
        if href and any(k in href.lower() for k in KEYWORDS):
            links.add(urljoin(site_url, href))
        

    for link in links:
        try:
            driver.get(link)
            time.sleep(7)
            scroll_pause_time = 2
            screen_height = driver.execute_script("return window.screen.height;")
            j = 1
            while True:
                driver.execute_script(f"window.scrollTo(0, {screen_height * j});")
                j += 1
                time.sleep(scroll_pause_time)
                new_height = driver.execute_script("return document.body.scrollHeight")
                if (screen_height * j) > new_height:
                    break

            emails |= extract_emails(driver.page_source)
        except:
            pass

    
    return emails
# -------- GOOGLE SHEETS AUTH --------
creds = Credentials.from_service_account_file(
    "service_account.json",
    scopes=[
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
)

client = gspread.authorize(creds)
sheet = client.open("Beauty_Comp_Lnkd").worksheet("Cosmetics")

# -------- ENSURE COLUMNS --------
header = sheet.row_values(1)

def ensure(col):
    if col not in header:
        sheet.update_cell(1, len(header) + 1, col)
        header.append(col)



ensure("Website")
ensure("Email")
ensure("Phone_Number")
ensure("Location")
ensure("Company_size")
ensure("Finished_Log")

header = sheet.row_values(1)

company_url_col = header.index("Company_Url") + 1
website_col = header.index("Website") + 1
Email_col = header.index("Email") + 1
phn_nubr_col = header.index("Phone_Number") + 1
finished_col = header.index("Finished_Log") + 1
loc_col = header.index("Location") + 1
compsize_col = header.index("Company_size") + 1


# -------- READ DATA --------
rows = sheet.get_all_values()[1:]
for i, row in enumerate(rows, start=2):
    if row[finished_col - 1].strip().upper() == "DONE":
        continue
    url = row[company_url_col - 1].strip()
    if not url:
        continue


    listed_jurl = url
    listed_jurl = str(listed_jurl) + 'about'
    #listed_jurl = re.sub('/life/','/about/',str(listed_jurl))
    job_link_path = listed_jurl

    if len(job_link_path) >= 200:
        job_link_path = job_link_path[0:200]

    job_link_path = job_link_path.replace('/','_').replace(':','_').replace('.','').replace('?','')
    file_exists = exists('/home/justdial/data/input/'+str(input_folder)+'/'+str(job_link_path)+'.html')
    if file_exists:
        pass
    else:
        print(i,'==>>',listed_jurl)
        driver.get(listed_jurl)
        time.sleep(8)
        scroll_pause_time = 2
        screen_height = driver.execute_script("return window.screen.height;")
        j = 1
        while True:
            driver.execute_script(f"window.scrollTo(0, {screen_height * j});")
            j += 1
            time.sleep(scroll_pause_time)
            new_height = driver.execute_script("return document.body.scrollHeight")
            if (screen_height * j) > new_height:
                break
        with open('/home/justdial/data/input/'+str(input_folder)+'/'+str(job_link_path)+'.html','w') as f:
            f.write(driver.page_source)
            f.close()

    HTMLFile = open('/home/justdial/data/input/'+str(input_folder)+'/'+str(job_link_path)+'.html', "r")
    jpage = HTMLFile.read()  
    jpage = re.sub(r'\n',' ',str(jpage))
    jpage = re.sub(r'<!--(.*?)-->','',str(jpage))
    jpage = re.sub(r'amp;','',str(jpage))

    try:
        website = re.findall(r'>\s*Website.*? href="(.*?)"',str(jpage))[0]
    except:
        website = ""

    try:
        phone = re.findall(r'>\s*Phone.*?href="tel:\s*(.*?)\s*"',str(jpage))[0]
    except:
        phone = ""
    try:
        loc = re.findall(r'>\s*Headquarters\s*(.*?)\s*</dd>',str(jpage))[0]
        loc = cleanhtml(loc)
        loc = re.sub(r'\s+',' ',str(loc))
    except:
        loc = ""

    try:
        csize = re.findall(r'>\s*Company size\s*(.*?)\s*</dd>',str(jpage))[0]
        csize = cleanhtml(csize)
        csize = re.sub(r'\s+',' ',str(csize))
    except:
        csize = ""

    emails =""
    # if website:
    #     emails = scrape_site_emails(website)
    #     if "website Error" in emails:
    #         emails =""
    #     emails = ", ".join(emails)

    time.sleep(2)
    sheet.batch_update([
            {"range": rowcol_to_a1(i, website_col), "values": [[website]]},
            {"range": rowcol_to_a1(i, Email_col), "values": [[emails]]},
            {"range": rowcol_to_a1(i, phn_nubr_col), "values": [[phone]]},
            {"range": rowcol_to_a1(i, loc_col), "values": [[loc]]},
            {"range": rowcol_to_a1(i, compsize_col), "values": [[csize]]},
            {"range": rowcol_to_a1(i, finished_col), "values": [["DONE"]]}
        ])

    print("Done")



    
    


driver.quit()
    
