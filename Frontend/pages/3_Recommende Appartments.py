import streamlit as st
import pandas as pd
import pickle
import json
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

st.set_page_config(page_title="Recommend Appartments")

location_df = pickle.load(open(r'C:\Users\ACER\Desktop\Projects\Machine Learning Based Real Estate System\Frontend\datasets\location_distance.pkl', 'rb'))

cosine_sim1 = pickle.load(open(r'C:\Users\ACER\Desktop\Projects\Machine Learning Based Real Estate System\Frontend\datasets\cosine_sim1.pkl', 'rb'))

cosine_sim2 = pickle.load(open(r'C:\Users\ACER\Desktop\Projects\Machine Learning Based Real Estate System\Frontend\datasets\cosine_sim2.pkl', 'rb'))

cosine_sim3 = pickle.load(open(r'C:\Users\ACER\Desktop\Projects\Machine Learning Based Real Estate System\Frontend\datasets\cosine_sim3.pkl', 'rb'))





def recommend_properties_with_scores(property_name, top_n = 247):
    
    cosine_sim_matrix = 0.5*cosine_sim1 + 0.8*cosine_sim2 + 1*cosine_sim3
    # cosine_sim_matrix = cosine_sim3
    
    # Get the similarity scores for the property using its name as the index
    sim_scores = list(enumerate(cosine_sim_matrix[location_df.index.get_loc(property_name)]))
    
    # Sort properties based on the similarity scores
    sorted_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)
    
    # Get the indices and scores of the top_n most similar properties
    top_indices = [i[0] for i in sorted_scores[1:top_n+1]]
    top_scores = [i[1] for i in sorted_scores[1:top_n+1]]
    
    # Retrieve the names of the properties using the indices
    top_properties = location_df.index[top_indices].tolist()
    
    # Create the Dataframe with the result
    recommendations_df = pd.DataFrame({
        'PropertyName' : top_properties,
        'SimilarityScore' : top_scores
    })
    
    # Return the top 10 most similar properties
    return recommendations_df







# st.dataframe(location_df)

st.title('Select Location and Radius')

selected_location = st.selectbox('Location', sorted(location_df.columns.to_list()))
radius = st.number_input('Radius in KMs')

if st.button('Search'): 
    result_ser = location_df[location_df[selected_location] < radius*1000][selected_location].sort_values()
    
    for key, value in result_ser.items():
        st.text(str(key) + " " + str(round(value/1000)) + "KMs")



st.title('Recommend Appartments')
selected_appartment = st.selectbox('Select an Appartment', sorted(location_df.index.to_list()))

if st.button('Recommend'):
    recommendation_df =  recommend_properties_with_scores(selected_appartment)
    
    st.dataframe(recommendation_df)