from os import clear
#HINT: You can call clear() to clear the output in the console.
from art import logo
print(logo)
should_stop=False

def find_highest_bid(bidding_record):
  highest_bid =0
  winner=""
  for bidder in bidding_record:
    bid_amount=bidding_record[bidder]
    if bid_amount>highest_bid:
      highest_bid=bid_amount
      winner=bidder
  print(f"The winner is {winner} with a bid of ${highest_bid}")
      
while not(should_stop):
  bids = {}
  name=input("What is your name?")
  price=int(input("Enter your bid price: $"))

  bids[name]=price
  
  ans=input("Is there any more bid?")
  if ans=="no":
    should_stop=True
    find_highest_bid(bids)
  elif ans=="yes":
    clear()

    

  