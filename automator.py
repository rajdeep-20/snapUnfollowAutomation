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
    """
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
            random_delay(0.5, 1.3)
        except TimeoutException:
            print("No confirmation prompt appeared (or timed out). Moving on!")
            
        print("Successfully processed friend!")
        
    except Exception as e:
        print(f"Error during unfollow flow: {e}")
        # If it fails, press back just in case a weird menu opened
        driver.press_keycode(4) # Android back button
        random_delay(1.0, 2.0)

if __name__ == '__main__':
    driver = None
    try:
        print("Starting Appium session...")
        driver = setup_driver()
        
        # Give the app some time to load initially
        print("Waiting for app to load...")
        random_delay(2.0, 4.0)
        
        # Find all visible friends in the list
        print("Scanning for friends in the list...")
        # The XPath below finds all clickable friend rows inside the main list
        friend_xpath = "//androidx.recyclerview.widget.RecyclerView/android.widget.FrameLayout/android.view.View"
        friends = WebDriverWait(driver, 10).until(
            EC.presence_of_all_elements_located((AppiumBy.XPATH, friend_xpath))
        )
        
        print(f"Found {len(friends)} friends on screen.")
        
        # Loop for unfollowing multiple people (limit to 3 for testing)
        num_to_unfollow = min(3, len(friends)) 
        while True:
            # print(f"\n--- Unfollowing person {i+1} of {num_to_unfollow} ---")
            
            # Note: After unfollowing, the list might shift, so we re-fetch the elements
            current_friends = driver.find_elements(AppiumBy.XPATH, friend_xpath)
            if not current_friends:
                print("No more friends found on screen.")
                break
                
            # We always take the first element in the list because the previous one was removed
            friend_to_remove = current_friends[0] 
            
            perform_unfollow(driver, friend_to_remove)
            
            # Delay between different unfollow actions to look natural
            random_delay(1.0, 3.0)
            
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        if driver:
            print("Closing session...")
            driver.quit()
