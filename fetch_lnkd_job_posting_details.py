import re
from lxml import html
import json
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
import time
import os
from os.path import exists
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import gspread
from google.oauth2.service_account import Credentials
from gspread.utils import rowcol_to_a1
#===================================================================================
input_folder = "Linkedin_Jobs_03022026"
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

# -------- GOOGLE SHEETS AUTH --------
creds = Credentials.from_service_account_file(
    "service_account.json",
    scopes=[
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
)

client = gspread.authorize(creds)
sheet = client.open("LinkedIn_quicken bookkeeping_job_postings").worksheet("Main_data")

# -------- ENSURE COLUMNS --------
header = sheet.row_values(1)

def ensure(col):
    if col not in header:
        sheet.update_cell(1, len(header) + 1, col)
        header.append(col)



ensure("Company_Name")
ensure("Job_Title")
ensure("Location")
ensure("Company_Size")
ensure("Company_Url")
ensure("Job_Description")
ensure("Finished_Log")

header = sheet.row_values(1)

jobposingurl_col = header.index("URL") + 1
company_name_col = header.index("Company_Name") + 1
company_jobtitle_col = header.index("Job_Title") + 1
company_location_col = header.index("Location") + 1
company_size_col = header.index("Company_Size") + 1
company_url_col = header.index("Company_Url") + 1
company_jobdesc_col = header.index("Job_Description") + 1
finished_col = header.index("Finished_Log") + 1

# -------- READ DATA --------
rows = sheet.get_all_values()[1:]
for i, row in enumerate(rows, start=2):
    if row[finished_col - 1].strip().upper() == "DONE":
        continue
    if row[finished_col - 1].strip() == "REJECTED":
        continue

    url = row[jobposingurl_col - 1].strip()
    if not url:
        continue






# dx = pd.read_csv('jurloutput.csv')
# jurls = dx['Linked_Url']
# #for i in range (0,len(jurls)):
# for i in range (0,20):
    
    listed_jurl = url
    job_link_path = listed_jurl

    if len(job_link_path) >= 200:
        job_link_path = job_link_path[0:200]

    job_link_path = job_link_path.replace('/','_').replace(':','_').replace('.','').replace('?','')
    file_exists = exists('/home/justdial/data/input/'+str(input_folder)+'/'+str(job_link_path)+'.html')
    if file_exists:
        print('present')
    else:
        
        driver.get(listed_jurl)
        time.sleep(8)
        if 'About the job' not in driver.page_source:
            print("Page Not loaded")
            time.sleep(20)
            continue
        ul = WebDriverWait(driver, 15).until(
        EC.visibility_of_element_located((By.XPATH, '//*[@id="workspace"]/div/div/div[2]/div/div[2]/div/div/div'))
        )
        scroll_position = 0
        scroll_step = 200   # pixels per scroll
        last_height = driver.execute_script("return arguments[0].scrollHeight;", ul)

        while scroll_position < last_height:
            scroll_position += scroll_step
            driver.execute_script("arguments[0].scrollTop = arguments[1];", ul, scroll_position)
            time.sleep(3)  # wait for jobs to load

            new_height = driver.execute_script("return arguments[0].scrollHeight;", ul)
            if new_height > last_height:
                last_height = new_height  # update if more jobs appeared
        with open('/home/justdial/data/input/'+str(input_folder)+'/'+str(job_link_path)+'.html','w') as f:
            f.write(driver.page_source)
            f.close()

    HTMLFile = open('/home/justdial/data/input/'+str(input_folder)+'/'+str(job_link_path)+'.html', "r")
    jpage = HTMLFile.read()  
    jpage = re.sub(r'\n',' ',str(jpage))
    jpage = re.sub(r'<!--(.*?)-->','',str(jpage))
    jpage = re.sub(r'amp;','',str(jpage))

    try:
        company_url = re.findall(r'href="https://www.linkedin.com/company/(.*?)"',str(jpage))[0]
        company_url = "https://www.linkedin.com/company/"+str(company_url)
    except:
        company_url =""
    if not company_url:
        #print("boss check this url",listed_jurl)
        sheet.batch_update([
            {"range": rowcol_to_a1(i, finished_col), "values": [["REJECTED"]]}
        ])
        continue
    comstring = re.findall(r'<title>\s*(.*?)\s*</title>',str(jpage))[0]
    conlist = comstring.split('|')
    company_name = conlist[1]
    job_title = conlist[0]
    #print('=============>>>>>>',company_name,job_title,company_url)
    # company_name = re.findall(r'<a class="_9409fce1 _3d34b661 dd98743b c2b8795b".*?>\s*(.*?)\s*</a>',str(jpage))[0]

    # location = re.findall(r'<span class="_75857cae">\s*(.*?)\s*</span>',str(jpage))[0]

    # job_title = re.findall(r'<title>\s*(.*?)\s*',str(jpage))[0]



    pattern = re.compile(
    r'\b(?:\d{1,3}(?:,\d{3})+|\d+)'
    r'(?:\s*-\s*(?:\d{1,3}(?:,\d{3})+|\d+)|\+)?'
    r'\s+employees?\b'
    )
    company_size = pattern.findall(jpage)[0]
    



    emp_text = company_size.replace("employees", "").strip()
    match = re.findall(r'\d+', emp_text.replace(",", ""))
    numbers = re.findall(r'\d+', emp_text.replace(",", ""))
    emp_count = int(numbers[-1]) if numbers else 0

    try:
        job_desc = re.findall(r'>About the job\s*(.*?)\s*</div></div></div></div></div></div>',str(jpage))[0]
        job_desc = cleanhtml(job_desc)
        job_desc = re.sub('\n',' ',str(job_desc))
    except:
        job_desc =""

    time.sleep(2)
    #print('=============>>>>>>',emp_count,company_name,job_title,company_url)
    if emp_count > 50:
        sheet.batch_update([
            {"range": rowcol_to_a1(i, company_name_col), "values": [[company_name]]},
            {"range": rowcol_to_a1(i, company_jobtitle_col), "values": [[job_title]]},
            # {"range": rowcol_to_a1(i, company_location_col), "values": [[location]]},
            {"range": rowcol_to_a1(i, company_size_col), "values": [[company_size]]},
            {"range": rowcol_to_a1(i, company_url_col), "values": [[company_url]]},
            {"range": rowcol_to_a1(i, company_jobdesc_col), "values": [[job_desc]]},
            {"range": rowcol_to_a1(i, finished_col), "values": [["REJECTED"]]}

        ])
        continue
    if row[company_name_col - 1].strip().upper() == company_name:
        sheet.batch_update([
             {"range": rowcol_to_a1(i, company_name_col), "values": [[company_name]]},
            {"range": rowcol_to_a1(i, company_jobtitle_col), "values": [[job_title]]},
            # {"range": rowcol_to_a1(i, company_location_col), "values": [[location]]},
            {"range": rowcol_to_a1(i, company_size_col), "values": [[company_size]]},
            {"range": rowcol_to_a1(i, company_url_col), "values": [[company_url]]},
            {"range": rowcol_to_a1(i, company_jobdesc_col), "values": [[job_desc]]},
            {"range": rowcol_to_a1(i, finished_col), "values": [["REJECTED"]]}
        ])
        continue
    

    sheet.batch_update([
            {"range": rowcol_to_a1(i, company_name_col), "values": [[company_name]]},
            {"range": rowcol_to_a1(i, company_jobtitle_col), "values": [[job_title]]},
            # {"range": rowcol_to_a1(i, company_location_col), "values": [[location]]},
            {"range": rowcol_to_a1(i, company_size_col), "values": [[company_size]]},
            {"range": rowcol_to_a1(i, company_url_col), "values": [[company_url]]},
            {"range": rowcol_to_a1(i, company_jobdesc_col), "values": [[job_desc]]},
            {"range": rowcol_to_a1(i, finished_col), "values": [["DONE"]]}
        ])

    print("Done")

    
   

    
    


    # my_dict={}
    # my_dict['Job_Link'] = listed_jurl
    # my_dict['Job_Title'] = job_title
    # my_dict['Company_Name'] = company_name
    # my_dict['Company_Size'] = company_size
    # my_dict['Location'] = location
    # my_dict['Company_Url'] = company_url
    # my_dict['Job_Description'] = job_desc
    # # my_dict[''] = 
    # # my_dict[''] = 

    # with open(out_csv, 'a', newline='') as file:
    #     deli='|'
    #     writer = csv.DictWriter(file, fieldnames=header_list)
    #     # Write the header row if the file is empty
    #     if file.tell() == 0:
    #         writer.writeheader()
    #     # Write the data row
    #     writer.writerow(my_dict)



    

    
   
    

   


    
    # div = driver.find_element(By.CSS_SELECTOR, "div.t-14.mt5")
    # # Extract industry (outer text before spans)
    # industry = div.get_attribute("innerText").split("\n")[0].strip()
    # # Extract company size (first span)
    # company_size = div.find_elements(By.CSS_SELECTOR, "span.jobs-company__inline-information")[0].text.strip()
    
    # about_com_ele = driver.find_element(By.CSS_SELECTOR, "p.jobs-company__company-description")
    # about_company = about_com_ele.text
    # posted_time = driver.find_element(By.XPATH, "//span[contains(text(),'ago')]").text.strip()

    # print("Job_name : ",job_title,"\n job_add : ",job_add,"\n Comapny Size : ",company_size,'\nPosted Time : ',posted_time)
    
   
   
    # print("category : ",industry,"\nAbout : ",about_company)
   

    
    
   



    