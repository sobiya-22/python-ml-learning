#Sobiya SHaikh Roll 67
#Assignment 4:-
# Write a python program that accepts a string to setup a password with
# following requirements:
# The password must be at least eight characters long
# It must contain at least one uppercase letter
# It must contain at least one lowercase letter
# It must contain at least one numeric digit
# The program checks the validity of password.

password = input("Enter the Password: ")

up=low=dig=0
if (len(password) >= 8): 
	for letter in password:
		if (letter.isupper()):
			up=1
		if (letter.islower()):
			low =1
		if(letter.isdigit()):
			dig = 1
		
else :
	print("Invalid Password. Please enter Password greater than 8")
	

if up !=1:
	print("Enter password with atleast one upperCase")
if low !=1 :
	print("Enter password with atleast one lowerCase")
if dig != 1:
	print("Enter password with atleast one digit")	
else :
	print("It is a valid password!\nEnter password atleat 8 characters long.\n")