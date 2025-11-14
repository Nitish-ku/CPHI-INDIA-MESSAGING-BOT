from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException, TimeoutException, NoSuchElementException
from selenium.webdriver.common.keys import Keys  # For SHIFT + ENTER
import pandas as pd
import time
import random

# Load data from Test.xlsx
input_file_path = r'/mnt/d/DeepThought/CPHI-India-Messaging-Bot/susmitha_input.xlsx'
df = pd.read_excel(input_file_path)  # Ensure Test.xlsx has columns 'Link' and 'Message'

# Initialize Chrome options and driver
options = Options()
options.add_argument("--start-maximized")
options.add_argument("--incognito")
driver = webdriver.Chrome(options=options)

# Define login credentials
email_address = ""
password_text = ""

# Function to type text slowly into an element
def type_slowly(element, text, delay=0.1):
    for char in text:
        element.send_keys(char)
        time.sleep(delay)

# Function to add a random sleep delay
def random_sleep(min_time=1, max_time=3):
    time.sleep(random.uniform(min_time, max_time))

# Function to log in with slow typing
def login():
    try:
        email_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, 'input[placeholder="Email Id"]'))
        )
        type_slowly(email_input, email_address, delay=0.1)
        random_sleep()

        password_input = driver.find_element(By.CSS_SELECTOR, 'input[placeholder="Password"]')
        type_slowly(password_input, password_text, delay=0.1)

        login_button = driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        login_button.click()
        random_sleep(2, 5)
    except TimeoutException:
        print("Login fields or button not found.")
    except Exception as e:
        print(f"An unexpected error occurred during login: {e}")

# Retry function for accessing a link and attempting login
def access_link_with_retry(link, retries=3):
    for attempt in range(retries):
        try:
            print(f"Attempt {attempt + 1} to access link: {link}")
            driver.get(link)
            login()
            return True
        except TimeoutException:
            print(f"Attempt {attempt + 1} failed for link: {link}. Retrying after wait...")
            random_sleep(5, 7)
        except Exception as e:
            print(f"An unexpected error occurred on attempt {attempt + 1} for link {link}: {e}")
            random_sleep(5, 7)
    print(f"Failed to access link: {link} after {retries} attempts.")
    return False

# Retry function for finding elements like "Chat now" button
def find_element_with_retry(by, value, retries=3, wait_time=10):
    for attempt in range(retries):
        try:
            element = WebDriverWait(driver, wait_time).until(EC.element_to_be_clickable((by, value)))
            return element
        except (TimeoutException, StaleElementReferenceException):
            print(f"Attempt {attempt + 1} failed to find element '{value}'. Retrying...")
            driver.refresh()
            random_sleep(5, 10)
        except Exception as e:
            print(f"An unexpected error occurred while finding element '{value}': {e}")
            driver.refresh()
            random_sleep(5, 10)
    print(f"Failed to locate element '{value}' after {retries} attempts.")
    return None

# Function to process links
def process_links(df, slice_start=0, slice_end=None):
    df_to_process = df.iloc[slice_start:slice_end] if slice_end else df.iloc[slice_start:]
    results = []

    for index, item in df_to_process.iterrows():
        link = item['Link']
        message = item['Message']
        status = "Failed"

        print(f"\nProcessing link {index + 1}/{len(df_to_process)}: {link}")

        if not access_link_with_retry(link):
            print(f"Skipping link: {link} due to access failure.")
            status = "Failed"
        else:
            try:
                popup = driver.find_element(By.CSS_SELECTOR,"div.modal-content.no-header")
                close_btn = driver.find_element(By.CSS_SELECTOR,"button.close.skip-feedback-rating")
                close_btn.click()
            except:
                pass
            chat_now_button = find_element_with_retry(By.CSS_SELECTOR, 'button.btn.btn-primary.init-chat')
            if chat_now_button:
                try:
                    chat_now_button.click()
                    print("Clicked the 'Chat now' button.")
                    chat_box = find_element_with_retry(By.CSS_SELECTOR, 'div.vexpo-chat-wrapper.open')
                    if chat_box:
                        try:
                            time.sleep(6)
                            message_box = driver.find_element(By.ID, 'chat-message-input')
                            for line in message.split("\n"):
                                message_box.send_keys(line)
                                message_box.send_keys(Keys.SHIFT + Keys.ENTER)
                                time.sleep(0.5)
                            print("Message block has been typed.")
                            time.sleep(2)
                            send_button = driver.find_element(By.ID, 'chat-message-send')
                            send_button.click()
                            status = "Sent"
                            random_sleep(1, 3)
                        except Exception as e:
                            print(f"Failed to send message for link {link}: {e}")
                            status = "Failed"
                    else:
                        print(f"Skipping link: {link} as chat box not found.")
                        status = "Failed"
                except Exception as e:
                    print(f"Failed to click 'Chat now' button for link {link}: {e}")
                    status = "Failed"
            else:
                print(f"Skipping link: {link} as 'Chat now' button not found.")
                status = "Failed"

        results.append({"Link": link, "Message": message, "Status": status})
        result_df = pd.DataFrame(results)
        result_file_path = r'C:\Users\mohit\Desktop\CPHI INDIA\Message_Bot_Shafi\Processed_Links_anuprita_22nov.xlsx'
        result_df.to_excel(result_file_path, index=False)
        random_sleep(2, 4)

    return results

# Process links in batches
batch_size = 6
for start in range(0, len(df), batch_size):
    end = min(start + batch_size, len(df))
    print(f"Processing batch: {start} to {end}")
    process_links(df, slice_start=start, slice_end=end)

# Close the browser
driver.quit()
print("\nAll links have been processed. Browser closed.")
