from django.urls import path

from . import views

urlpatterns = [
    path("search/", views.SearchView.as_view()),
    path("assistant/status/", views.StatusView.as_view()),
    path("assistant/chat/", views.ChatView.as_view()),
    path("assistant/conversations/", views.ConversationListView.as_view()),
    path("assistant/conversations/<int:pk>/", views.ConversationDetailView.as_view()),
]
