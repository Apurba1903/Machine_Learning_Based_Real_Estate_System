import streamlit as st
import pandas as pd
import plotly.express as px
import pickle
from wordcloud import WordCloud
import matplotlib.pyplot as plt
import seaborn as sns


st.set_page_config(page_title="Plotting Demo", page_icon="📈")

st.title('Analytics')  

new_df = pd.read_csv(r'C:\Users\ACER\Desktop\Projects\Machine Learning Based Real Estate System\Frontend\datasets\data_viz1.csv')

features_text = pickle.load(open(r'C:\Users\ACER\Desktop\Projects\Machine Learning Based Real Estate System\Frontend\datasets\features_text.pkl', 'rb'))




group_df = new_df.groupby('sector')[['price', 'price_per_sqft', 'built_up_area', 'latitude', 'longitude']].mean()



st.header('Sector-wise Price Distribution')

fig = px.scatter_mapbox(
    group_df,
    lat='latitude',
    lon='longitude',
    color='price_per_sqft',
    size='built_up_area',
    color_continuous_scale=px.colors.cyclical.IceFire,
    zoom=10,
    mapbox_style="open-street-map",
    hover_name=group_df.index,
    width=1200,
    height=800
)

st.plotly_chart(fig, use_container_width=True)

st.header('Feature Word Cloud')

plt.rcParams['font.family'] = 'Arial'

wordcloud = WordCloud(             
                    width=800,
                    height=400,
                    background_color='white',
                    stopwords=set(['s']),
                    min_font_size = 10
                    ).generate(features_text)

plt.figure(figsize=(8, 8), facecolor=None)
plt.imshow(wordcloud, interpolation='bilinear')
plt.axis("off")
plt.tight_layout(pad=0)
st.pyplot(plt)

st.header('Scatter Plot of Area vs Price')

property_type = st.selectbox('Select Property Type', ['Flat', 'House'], key='property_type')

if property_type == 'House':
    fig1 = px.scatter(
    new_df[new_df['property_type'] == 'house'],
    x='built_up_area', 
    y='price', 
    color='bedRoom', 
    title='Area vs Price for House')
else:
    fig1 = px.scatter(
    new_df[new_df['property_type'] == 'flat'],
    x='built_up_area', 
    y='price', 
    color='bedRoom', 
    title='Area vs Price for Flat')

st.plotly_chart(fig1, use_container_width=True)





st.header('Pie Chart of Bedroom Distribution')


sector_options = new_df['sector'].unique().tolist()
sector_options.insert(0, 'overall')

selected_sector = st.selectbox('Select Sector', sector_options)


if selected_sector == 'overall':
    fig2 = px.pie(new_df, names='bedRoom')
    st.plotly_chart(fig2, use_container_width=True)
else:
    fig2 = px.pie(new_df[new_df['sector'] == selected_sector], names='bedRoom', title=f'Bedroom Distribution in {selected_sector}')
    st.plotly_chart(fig2, use_container_width=True)



st.header('Side by Side BHK Price Comparison')

# Create side by side boxplots of the total bill amounts by day
fig3= px.box(new_df[new_df['bedRoom'] <= 4],x='bedRoom', y='price', title='BHK Price Range')

st.plotly_chart(fig3, use_container_width=True)



st.header('Side by Side DistPlot for Property Type')

fig4 = sns.displot(
    data=new_df,
    x='price',
    hue='property_type',
    kind='kde',
    fill=True,
    alpha=0.4,
    palette={'flat': '#38bdf8', 'house': '#f97316'},
    height=6,
    aspect=1.6)

st.pyplot(fig4, use_container_width=True)

