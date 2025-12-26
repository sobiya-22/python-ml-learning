import math
def polygon(t,length,n):
    angle=360/n
    """hello ssup"""
    for i in range(n):
        t.fd(length)
        t.lt(angle)

def circle(t,radius):
    circumference=2*math.pi*radius
    n=int(circumference/3)+1
    length=circumference/n
    polygon(t,length,n)

num=int(input("Enter the number of sides of polygon: "))
length=int(input("Enter the length: "))

import turtle
 
poly=turtle.Turtle()
# polygon(poly,length,num)

rad=int(input("Enter the radius of the circle: "))
circle(poly,rad)

turtle.mainloop()
