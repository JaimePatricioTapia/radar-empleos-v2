from src.search.ingestion import _queries_for_source


def test_mining_mode_adds_sector_context_to_general_portal_queries():
    queries = _queries_for_source(
        "chiletrabajos",
        ["Analista Funcional"],
        ["Gestión de proyectos TI"],
        "Solo minería",
    )

    assert len(queries) == 6
    assert all('"Analista Funcional"' in query or '"Gestión de proyectos TI"' in query for query, _ in queries)
    assert any('"minería"' in query for query, _ in queries)
    assert any('"faena minera"' in query for query, _ in queries)
    assert any('"servicios mineros"' in query for query, _ in queries)


def test_mining_mode_groups_linkedin_roles_with_mining_scope():
    queries = _queries_for_source(
        "linkedin",
        ["Business Analyst"],
        ["Análisis de datos"],
        "Solo minería",
    )

    assert len(queries) == 1
    query, label = queries[0]
    assert '"Business Analyst"' in query
    assert '"Análisis de datos"' in query
    assert "AND" in query
    assert '"minería"' in query
    assert '"servicios mineros"' in query
    assert "minería" in label


def test_company_career_portals_keep_role_queries_inside_mining_employer():
    for source in ("codelco", "finning"):
        queries = _queries_for_source(source, ["Analista Funcional"], [], "Solo minería")
        assert queries == [("Analista Funcional", "Analista Funcional")]


def test_all_industries_preserves_existing_search_strategy():
    assert _queries_for_source(
        "chiletrabajos",
        ["Analista Funcional"],
        ["Gestión de proyectos TI"],
        "Todas las industrias",
    ) == [
        ("Analista Funcional", "Analista Funcional"),
        ("Gestión de proyectos TI", "Gestión de proyectos TI"),
    ]


def test_finining_career_results_are_recognized_as_mining_supplier():
    from src.search.processing import classify_sector

    offer = {
        "source": "finning",
        "title": "Analista Funcional",
        "company": "Finning",
        "description": "Responsable de análisis de procesos y sistemas.",
    }
    assert classify_sector(offer) == "PROVEEDOR_MINERO"
