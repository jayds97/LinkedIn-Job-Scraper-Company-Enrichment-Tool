import re
import json
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import time
import csv
import pandas as pd
import os
from os.path import exists
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

#===================================================================================
out_csv = 'google_urls.csv'
csv_exists = exists(out_csv)
if csv_exists:
    print(f"csv exists in path {out_csv},removing now ....")
    os.remove(out_csv)

df = pd.DataFrame(columns=['Url'])
header_list=df.columns
print(f"creating new CSV...")
df.to_csv(out_csv,sep="|",index=False,header=False)

#==========================================================================================
options = uc.ChromeOptions()
driver = uc.Chrome(version_main=143, options=options)
main_jurl_list =[]

#driver.get('https://www.linkedin.com/login')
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
time.sleep(10)

print("✅ Logged in with cookies!")


count = 0
while True:
    driver.get('https://www.linkedin.com/jobs/search-results/?f_TPR=r604800&geoId=103644278&keywords=sales%20development%20representative&start='+str(count))
    
    time.sleep(5)

    ul = WebDriverWait(driver, 15).until(
    EC.visibility_of_element_located((By.XPATH, '//*[@id="main"]/div/div[2]/div[1]/ul'))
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
    

    links = [a.get_attribute("href") for a in ul.find_elements(By.TAG_NAME, "a")]

    job_links = [l for l in links if l and l.startswith("https://www.linkedin.com/jobs/search-results")]
    print(len(job_links))
    for link in job_links:
        main_jurl_list.append(link)
        

     # check if "Next" button exists
    try:
        next_btn = driver.find_element(
            By.CSS_SELECTOR,
            "button.artdeco-button.jobs-search-pagination__button--next"
        )
        if next_btn.is_enabled():
            next_btn.click()
            count += 25
            time.sleep(3)  # wait for next page to load
        else:
            print("🚫 Next button disabled, stopping.")
            break
    except:
        print("🚫 No Next button, stopping.")
        break

    


with open('jurloutput.csv', mode='w', newline='') as file:
    writer = csv.writer(file)
    writer.writerows(main_jurl_list)   

driver.quit()
