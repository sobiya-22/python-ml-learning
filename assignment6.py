#Sobiya Shaikh Roll 67
#Assignment 6:-
# Write a Python program to sort a tuple by its float element.

students =()

n = int(input("Enter the number of students: "))
for i in range (1,n+1):
	print(f"Student {i}")
	name = input("Enter the name: ")
	roll = int(input("Enter the roll number: "))
	marks = int(input("Enter your marks: "))
	students = students + ((roll,name,marks),)

# print(students)
student_sort=tuple(sorted(students ,key=lambda x: x[2] ,reverse=True))

print(student_sort)
 
