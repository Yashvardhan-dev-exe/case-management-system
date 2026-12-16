from django.urls import path
from . import views

urlpatterns = [

    path("", views.client_list, name="client_list"),

    path("add/", views.add_client, name="add_client"),

    path("edit/<int:pk>/", views.edit_client, name="edit_client"),
    path("edit/<int:pk>/workflow/", views.client_workflow_edit, name="client_workflow_edit"),

    path("delete/<int:pk>/", views.delete_client, name="delete_client"),

    path("view/<int:pk>/", views.client_detail, name="client_detail"),
    path("view/<int:pk>/autosave/", views.workflow_autosave, name="workflow_autosave"),
    path("<int:pk>/", views.client_detail, name="client_detail_legacy"),

]
