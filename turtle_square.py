def square(t,len):
    for i in range(4):
        t.fd(len)
        t.lt(90)

length=int(input("Enter the length: "))
import turtle
bob=turtle.Turtle()

square(bob,length)
turtle.mainloop