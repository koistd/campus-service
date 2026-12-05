from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from portal.decorators import staff_or_admin_required
from portal.forms import KnowledgeArticleForm
from portal.models import KnowledgeArticle


def knowledge_list(request):
    articles = KnowledgeArticle.objects.all()
    query = request.GET.get("q", "").strip()[:100]
    if query:
        articles = articles.filter(Q(title__icontains=query) | Q(body__icontains=query))
    return render(
        request,
        "knowledge/list.html",
        {"articles": articles, "query": query},
    )


@staff_or_admin_required
def knowledge_create(request):
    form = KnowledgeArticleForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        article = form.save(commit=False)
        article.author = request.user
        article.save()
        messages.success(request, "Knowledge article created.")
        return redirect("knowledge_list")
    return render(request, "knowledge/form.html", {"form": form, "heading": "New article"})


@staff_or_admin_required
def knowledge_update(request, pk):
    article = get_object_or_404(KnowledgeArticle, pk=pk)
    form = KnowledgeArticleForm(request.POST or None, instance=article)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Knowledge article updated.")
        return redirect("knowledge_list")
    return render(
        request,
        "knowledge/form.html",
        {"form": form, "heading": f"Edit: {article.title}", "article": article},
    )


@staff_or_admin_required
@require_POST
def knowledge_delete(request, pk):
    article = get_object_or_404(KnowledgeArticle, pk=pk)
    article.delete()
    messages.success(request, "Knowledge article deleted.")
    return redirect("knowledge_list")
