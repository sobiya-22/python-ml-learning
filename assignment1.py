#Sobiya Shaikh Roll no 59
#Assignment 1:-
# Write a python program that accepts seconds as input of type integer. The
# program should convert seconds in hours, minutes and seconds.

seconds=int(input("Enter the time in seconds: "))
days=seconds//86400
rem_days=seconds%86400
hour=rem_days//3600
remain=seconds%3600
minutes= remain//60
sec=remain%60

print("Days: ",days)
print("Hour: ",hour)
print("Minutes: ",minutes)
print("Seconds: ",sec)