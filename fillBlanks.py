#this is a comment
word_list=["sobiya","arundhati","tanaya","tanishqa"]

import random
end_of_game=False

chosen_word=random.choice(word_list)
print(chosen_word)

display=[]
lives=6
for _ in range (len(chosen_word)):
    display += "_"
while not end_of_game:
    guess =input("Guess a Letter: ").lower()

    for position in range(len(chosen_word)):
        letter = chosen_word[position]
        if letter==guess:
            display[position] = letter
    print(display)

    if guess not in chosen_word:
        lives-=1
        if lives==0:
            end_of_game=True
            print("You Lose!")
    if "_" not in display:
        end_of_game=True
        print("You Win!")
