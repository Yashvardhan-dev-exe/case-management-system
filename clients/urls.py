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
    path("doctors/", views.doctor_list, name="doctor_list"),
    path("doctors/add/", views.add_doctor, name="add_doctor"),
    path("doctors/<int:pk>/edit/", views.edit_doctor, name="edit_doctor"),
    path("doctors/<int:pk>/delete/", views.delete_doctor, name="delete_doctor"),
    path("<int:pk>/", views.client_detail, name="client_detail_legacy"),

]
