import os

home_directory = os.path.expanduser("~")
file_path = os.path.join(home_directory, 'Documents', 'my_file.txt')

# Now save the file in the user's Documents folder
with open(file_path, 'w') as f:
    f.write("Data saved in the Documents folder!")
