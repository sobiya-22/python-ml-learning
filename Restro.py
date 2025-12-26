import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Load the restaurant data
restaurant_data = pd.read_csv('restaurant_data.csv')

# Create a TF-IDF vectorizer
vectorizer = TfidfVectorizer()

# Compute the TF-IDF matrix
tfidf_matrix = vectorizer.fit_transform(restaurant_data['description'])

# Compute the cosine similarity matrix
cosine_sim = cosine_similarity(tfidf_matrix, tfidf_matrix)

# Function to get top recommendations
def get_recommendations(restaurant_name, cosine_sim_matrix, restaurant_data):
    # Get the index of the restaurant
    idx = restaurant_data[restaurant_data['name'] == restaurant_name].index[0]
    
    # Get the pairwise similarity scores
    sim_scores = list(enumerate(cosine_sim_matrix[idx]))
    
    # Sort the restaurants based on similarity scores
    sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)
    
    # Get the top 5 similar restaurants
    top_restaurants = [restaurant_data.iloc[score[0]]['name'] for score in sim_scores[1:6]]
    
    return top_restaurants

# Get recommendations for a specific restaurant
recommendations = get_recommendations('Restaurant A', cosine_sim, restaurant_data)
print(recommendations)