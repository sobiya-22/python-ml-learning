#Sobiya Shaikh Roll no 67
#Assignment 3:-
# Control structures
# Floyd's triangle is a right-angled triangular array of natural numbers
# Write a python program to print the Floyd triangle

print("The triangle is: ")

a =1
i=1

n = int(input("Enter the rows: "))
while(i<=n):
	j=1
	while(j<=i):

		print(a,end=' ')
		
		j=j+1
		a=a+1
	print()
	i=i+1