"""Reusable test suites. Each suite is a base class whose name does not start with "Test", so pytest collects only
the subclasses that bind it to a model (a fixture and class attributes). A later frame revision reuses a suite with
one subclass."""
