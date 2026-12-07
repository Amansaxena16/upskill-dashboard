from django.urls import path

from . import api

urlpatterns = [
    path("meta/", api.MetaView.as_view()),
    path("coaches/", api.CoachListView.as_view()),
    path("students/", api.StudentListView.as_view()),
    path("students/<int:student_id>/", api.StudentDetailView.as_view()),
    path("students/<int:student_id>/enrollments/", api.EnrollView.as_view()),
    path("students/<int:student_id>/notes/", api.NotesView.as_view()),
]
