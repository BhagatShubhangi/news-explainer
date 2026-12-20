from shared import cluster_articles


def art(title, source, ts):
    return {"title": title, "source": source, "published_timestamp": ts}


def test_same_story_from_two_outlets_forms_a_multi_source_cluster():
    articles = [
        art("Supreme Court stays demolition drive in northern state", "BBC", 300.0),
        art("Supreme Court halts demolition drive after petition", "The Hindu", 200.0),
        art("Rupee weakens against dollar on fund outflows", "Livemint", 100.0),
        art("Chandrayaan spacecraft enters lunar orbit", "NDTV", 90.0),
    ]
    clusters = cluster_articles(articles)
    assert len(clusters) == 1
    assert clusters[0]["count"] == 2
    assert clusters[0]["multi_source"] is True
    assert clusters[0]["sources"] == ["BBC", "The Hindu"]


def test_unrelated_articles_do_not_cluster():
    articles = [
        art("Rupee weakens against dollar", "Livemint", 3.0),
        art("Chandrayaan spacecraft enters lunar orbit", "NDTV", 2.0),
        art("Dengue cases rise across Delhi hospitals", "The Hindu", 1.0),
    ]
    assert cluster_articles(articles) == []


def test_empty_input():
    assert cluster_articles([]) == []
