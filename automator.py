import time
import random
from appium import webdriver
from appium.options.android import UiAutomator2Options
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, TimeoutException
from selenium.webdriver.common.actions.action_builder import ActionBuilder
from selenium.webdriver.common.actions.pointer_input import PointerInput
from selenium.webdriver.common.actions import interaction

def random_delay(min_seconds=1.0, max_seconds=3.0):
    """Introduce a random delay to simulate human interaction."""
    delay = random.uniform(min_seconds, max_seconds)
    print(f"Sleeping for {delay:.2f} seconds...")
    time.sleep(delay)

def setup_driver():
    """Configure and initialize the Appium driver."""
    options = UiAutomator2Options()
    
    # Make sure to connect your device and get the name via `adb devices`
    options.platform_name = 'Android'
    # options.device_name = 'YOUR_DEVICE_ID' # e.g., 'emulator-5554' or physical device ID
    
    # Snapchat app details
    options.app_package = 'com.snapchat.android'
    options.app_activity = 'com.snap.mushroom.MainActivity'
    
    # Don't reset app state between sessions (so you stay logged in)
    options.no_reset = True 

    # Appium server URL (default local)
    appium_server_url = 'http://127.0.0.1:4723'
    
    driver = webdriver.Remote(appium_server_url, options=options)
    return driver

def tap_element_right_side(driver, element):
    """Taps on the far right side of a given element (where the X button is)."""
    rect = element.rect
    # Calculate coordinates: 70 pixels from the right edge, vertically centered
    target_x = int(rect['x'] + rect['width'] - 70)
    target_y = int(rect['y'] + (rect['height'] / 2))
    
    print(f"Tapping 'X' button at coordinates: ({target_x}, {target_y})")
    
    pointer = PointerInput(interaction.POINTER_TOUCH, "touch")
    action = ActionBuilder(driver, mouse=pointer)
    action.pointer_action.move_to_location(target_x, target_y)
    action.pointer_action.pointer_down()
    action.pointer_action.pause(0.1)
    action.pointer_action.pointer_up()
    action.perform()

def perform_unfollow(driver, friend_element):
    """
    Performs the unfollow flow by clicking the X button.
    Returns True if the confirmation ('Yes') button was tapped, False otherwise.
    """
    yes_tapped = False
    try:
        # 1. Tap the X button on the right side of the row
        tap_element_right_side(driver, friend_element)
        
        # Wait for potential animation or dialog
        random_delay(0.5, 1.9) 
        
        # 2. Check for a confirmation dialog (if any)
        try:
            print("Checking for confirmation prompt...")
            # We wait a short time (3 secs) since it might just remove instantly
            # The 'Yes'/'Remove' button in Snapchat's custom dialog doesn't have text in the XML, 
            # but it is the only 'android.view.View' directly inside the 'dialog_content' container.
            confirm_xpath = "//*[@resource-id='com.snapchat.android:id/dialog_content']/android.view.View"
            confirm_btn = WebDriverWait(driver, 3).until(
                EC.presence_of_element_located((AppiumBy.XPATH, confirm_xpath))
            )
            print("Clicking confirmation ('Yes')...")
            confirm_btn.click()
            yes_tapped = True
            random_delay(0.5, 1.3)
        except TimeoutException:
            print("No confirmation prompt appeared (or timed out). Moving on!")
            
        print("Successfully processed friend!")
        
    except Exception as e:
        print(f"Error during unfollow flow: {e}")
        # If it fails, press back just in case a weird menu opened
        driver.press_keycode(4) # Android back button
        random_delay(1.0, 2.0)
    
    return yes_tapped

def reopen_manage_accounts(driver):
    """
    Navigates back to the previous page (page1.xml), clicks 'Manage accounts I follow',
    lands on page2.xml, clicks the 'Edit' option, and prepares for unfollowing.
    """
    print("Performing task: pressing Back to return to previous page (page1)...")
    driver.press_keycode(4)  # Android back button
    random_delay(2.0, 3.5)

    print("Locating 'Manage accounts I follow' on page1...")
    manage_xpath = "//*[@text='Manage accounts I follow']"
    try:
        manage_btn = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((AppiumBy.XPATH, manage_xpath))
        )
        manage_btn.click()
    except TimeoutException:
        print("Not found immediately, scrolling down to locate 'Manage accounts I follow'...")
        manage_btn = driver.find_element(
            AppiumBy.ANDROID_UIAUTOMATOR,
            'new UiScrollable(new UiSelector().scrollable(true)).scrollIntoView(new UiSelector().text("Manage accounts I follow"))'
        )
        manage_btn.click()

    print("Successfully clicked 'Manage accounts I follow'. Waiting for page2 (Following) to load...")
    random_delay(2.0, 3.5)

    # Click the "Edit" option on page2
    print("Locating and clicking 'Edit' option on Following page...")
    try:
        edit_btn = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((AppiumBy.XPATH, "//*[@text='Edit']"))
        )
        edit_btn.click()
        print("Successfully clicked 'Edit' button.")
        random_delay(0.5, 2.0)
    except TimeoutException:
        print("Could not find 'Edit' button or already in edit mode.")

if __name__ == '__main__':
    driver = None
    try:
        print("Starting Appium session...")
        driver = setup_driver()
        
        # Give the app some time to load initially
        print("Waiting for app to load...")
        random_delay(2.0, 4.0)

        # Check if 'Edit' button is visible initially on page2
        try:
            edit_buttons = driver.find_elements(AppiumBy.XPATH, "//*[@text='Edit']")
            if edit_buttons:
                print("Found 'Edit' button on initial screen, clicking it...")
                edit_buttons[0].click()
                random_delay(1.5, 2.5)
        except Exception as e:
            print(f"Error checking initial 'Edit' button: {e}")
        
        # Find all visible friends in the list
        print("Scanning for friends in the list...")
        # The XPath below finds all clickable friend rows inside the main list
        friend_xpath = "//androidx.recyclerview.widget.RecyclerView/android.widget.FrameLayout/android.view.View"
        friends = WebDriverWait(driver, 10).until(
            EC.presence_of_all_elements_located((AppiumBy.XPATH, friend_xpath))
        )
        
        print(f"Found {len(friends)} friends on screen.")
        
        # Loop for unfollowing accounts with batch refreshing after 100 "Yes" taps
        yes_taps_count = 0
        BATCH_THRESHOLD = 50

        while True:
            # Note: After unfollowing, the list might shift, so we re-fetch the elements
            current_friends = driver.find_elements(AppiumBy.XPATH, friend_xpath)
            if not current_friends:
                print("No more friends found on screen.")
                break
                
            # We always take the first element in the list because the previous one was removed
            friend_to_remove = current_friends[0] 
            
            yes_tapped = perform_unfollow(driver, friend_to_remove)
            if yes_tapped:
                yes_taps_count += 1
                print(f"'Yes' tapped! Count: {yes_taps_count}/{BATCH_THRESHOLD}")

            # After 100 "Yes" taps, hit back, re-enter "Manage accounts I follow", and click "Edit"
            if yes_taps_count >= BATCH_THRESHOLD:
                print(f"Reached {BATCH_THRESHOLD} 'Yes' taps! Triggering refresh task...")
                reopen_manage_accounts(driver)
                yes_taps_count = 0  # Reset batch counter

                # Wait for the friends list to reappear after clicking Edit
                try:
                    WebDriverWait(driver, 10).until(
                        EC.presence_of_all_elements_located((AppiumBy.XPATH, friend_xpath))
                    )
                except TimeoutException:
                    print("Timed out waiting for friend list to reload after reopening.")

            # Delay between different unfollow actions to look natural
            random_delay(1.0, 3.0)
            
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        if driver:
            print("Closing session...")
            driver.quit()
