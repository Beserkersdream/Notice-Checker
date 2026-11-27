***********( For Version - 1.1 )***********

Q. How to Use?
- Install the required modules.(pip install requests beautifulsoup4)
- All changes will be in Variables only.
- Change the URL to your notice board's URL.
- Change the DESKTOP path to the path you want.
- Add the Keywords you need in the Keyword List.
- That's it, Now Run it, after running you will see a file appear on the path you mentioned.
- And the next time you will run it, the file will overwrite and show up new notices in your interest.


Q. How it Works?
- Used Modules >>
  - datetime: To process dates in correct format(DD-MM-YYYY)
  - json: To read and write json files
  - pathlib: To deal with file paths and to get path of the root directory
  - re(regular expression): To find Date patterns and To substitute a highlighted keyword in place of normal keyword
  - requests: to fetch the HTML content of the webpage
  - bs4(beautifulsoup4): To parse the fetched html and filter out text materials like headlines, dates etc. by discarding html tags using python conditions and string class methods
- Fetches HTML content from the given website URL.
- Clears out and filters out the headlines, dates etc. from the fetched content by discarding HTML tags and filtering out headlines by the last check date through the notice_state.json file.
- Checks for provided keywords in the text remaining, and saves the headings containing the matched keyword after highlighting it with colored squares.
- Clears the already existing matched notices and Write those lines in important_notices.txt.
- Updates the notice_state.json with the date of the last notice checked.
