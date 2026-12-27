from django.urls import path
from . import views

urlpatterns = [
    path('', views.JournalListAPI.as_view(), name='journal-list'),
    path('create/', views.JournalCreateAPI.as_view(), name='journal-create'),
    path('<int:pk>/post/', views.JournalPostAPI.as_view(), name='journal-post'),
]