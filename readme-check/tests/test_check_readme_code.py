"""Tests for readme-check/check_readme_code.py. Run after every change to it:

    python -I readme-check/tests/test_check_readme_code.py
"""

import os
import pathlib
import subprocess
import sys
import tempfile
import textwrap
import unittest

SCRIPT = pathlib.Path(__file__).parents[1] / "check_readme_code.py"

POM = """<project>
  <parent>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-parent</artifactId>
    <version>4.2.1</version>
  </parent>
  <properties>
    <java.version>25</java.version>
  </properties>
</project>
"""
JAVA = """package com.codenotfound.demo;

public class Greeter {

  public String greet(String name) {
    return "Hello " + name;
  }
}
"""
YAML = """app:
  greeting: Hello
"""
GRAPHQL_SCHEMA = """type Query {
  greeting(id: ID!): String
}
"""
GRAPHQL_QUERY = """query greeting($id: ID!) {
  greeting(id: $id)
}
"""
# the part of spring-boot-dependencies-4.2.1.pom the check reads, in a fake ~/.m2: no download
BOOT_BOM = """<project>
  <properties>
    <graphql-java.version>26.2</graphql-java.version>
    <spring-graphql.version>2.1.1</spring-graphql.version>
    <spring-kafka.version>4.2.1</spring-kafka.version>
    <spring-ws.version>5.1.0</spring-ws.version>
  </properties>
</project>
"""


def run(readme, maven=True):
    """Exit code and output of the check on one tutorial with the given README."""
    with tempfile.TemporaryDirectory() as root:
        tutorial = pathlib.Path(root, "demo-hello-world")
        tutorial.mkdir()
        if maven:
            (tutorial / ".mvn" / "wrapper").mkdir(parents=True)
            (tutorial / ".mvn" / "wrapper" / "maven-wrapper.properties").write_text(
                "distributionUrl=https://repo.maven.apache.org/maven2/org/apache/maven/apache-maven/"
                "3.10.3/apache-maven-3.10.3-bin.zip\n", encoding="utf-8")
            (tutorial / "pom.xml").write_text(POM, encoding="utf-8")
        (tutorial / "Greeter.java").write_text(JAVA, encoding="utf-8")
        (tutorial / "application.yml").write_text(YAML, encoding="utf-8")
        (tutorial / "schema.graphqls").write_text(GRAPHQL_SCHEMA, encoding="utf-8")
        (tutorial / "greeting.graphql").write_text(GRAPHQL_QUERY, encoding="utf-8")
        (tutorial / "README.md").write_text(textwrap.dedent(readme), encoding="utf-8")
        home = pathlib.Path(root, "home")
        bom = (home / ".m2" / "repository" / "org" / "springframework" / "boot"
               / "spring-boot-dependencies" / "4.2.1" / "spring-boot-dependencies-4.2.1.pom")
        bom.parent.mkdir(parents=True)
        bom.write_text(BOOT_BOM, encoding="utf-8")
        env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
        result = subprocess.run([sys.executable, "-I", str(SCRIPT), root], env=env,
                                capture_output=True, text=True, encoding="utf-8")
        return result.returncode, result.stdout


class CheckReadmeCodeTest(unittest.TestCase):

    def test_matching_readme_passes(self):
        code, output = run("""\
            # Demo

            * Maven 3.10 (provided by the Maven wrapper)
            * Spring Boot 4.2
            * Java 25
            - Java 25
            * Spring Kafka 4.2 (managed by Spring Boot)
            * Spring WS 5.1.0 (managed by Spring Boot)
            * PrimeFaces 16.0 (managed by JoinFaces)
            * Apache WSS4J 4.0 (comes with Spring WS)

            [Spring Initializr](https://start.spring.io/#!platformVersion=4.2.1&jvmVersion=25)

            ```java
            public String greet(String name) {
            return "Hello " + name;
            }
            ```

            1. An indented block in a list, with text after the language:

               ```yml title="application.yml"
               app:
                 greeting: Hello
               ```

            <!-- readme-check: skip -->
            ```java
            new Greeter().greet("you");
            ```

            ```bash
            ./mvnw test
            ```

            ```text
            Hello you
            ```

            ```mermaid
            flowchart TD
            ```
            """)
        self.assertEqual(0, code, output)
        self.assertIn("Checked 1 tutorials: 0 code block(s) and 0 version(s) out of sync, "
                      "0 local user name(s) shown.", output)

    def test_code_that_is_not_in_the_module_fails(self):
        code, output = run("""\
            ```java
            return "Bye " + name;
            ```

               ```yaml
               app:
                 greeting: Bye
               ```
            """)
        self.assertEqual(1, code)
        self.assertIn("README.md:1: java block starting with 'return \"Bye \" + name;' does not "
                      "match any file", output)
        self.assertIn("README.md:5: yaml block starting with 'app:' does not match", output)

    def test_a_tutorial_without_maven_is_checked(self):
        code, output = run("""\
            * Istio 1.32

            ```yaml
            app:
              greeting: Hello
            ```
            """, maven=False)
        self.assertEqual(0, code, output)
        self.assertIn("Checked 1 tutorials", output)

        code, output = run("""\
            * Java 25

            ```yaml
            app:
              greeting: Bye
            ```
            """, maven=False)
        self.assertEqual(1, code)
        self.assertIn("README.md:1: shows Java 25, but demo-hello-world/ uses no version", output)
        self.assertIn("README.md:3: yaml block starting with 'app:' does not match", output)

    def test_block_without_a_known_language_fails(self):
        code, output = run("""\
            ```
            Hello you
            ```

            ```Java
            return "Hello " + name;
            ```

            ```java
            return "Hello " + name;
            """)
        self.assertEqual(1, code)
        self.assertIn("README.md:1: code block names no language", output)
        self.assertIn("README.md:5: unknown language 'Java'", output)
        self.assertIn("README.md:9: code block is never closed", output)

    def test_wrong_versions_fail(self):
        code, output = run("""\
            * Maven 3.9 (provided by the Maven wrapper)
            * Spring Boot 4.1
            - Java 21
            * Apache Avro 1.12

            [Spring Initializr](https://start.spring.io/#!platformVersion=4.1.0&jvmVersion=25)
            """)
        self.assertEqual(1, code)
        self.assertIn("README.md:1: shows Maven 3.9, but demo-hello-world/ uses 3.10.3", output)
        self.assertIn("README.md:2: shows Spring Boot 4.1, but demo-hello-world/ uses 4.2.1", output)
        self.assertIn("README.md:3: shows Java 21, but demo-hello-world/ uses 25", output)
        self.assertIn("README.md:4: shows Apache Avro 1.12, but demo-hello-world/ uses no version",
                      output)
        self.assertIn("README.md:6: shows Spring Boot 4.1.0, but demo-hello-world/ uses 4.2.1", output)

    def test_versions_managed_by_spring_boot_are_checked_against_its_bom(self):
        code, output = run("""\
            * Spring Kafka 4.1 (managed by Spring Boot)
            * Spring WS 5.1
            * Spring AI 2.0 (managed by Spring Boot)
            """)
        self.assertEqual(1, code)
        self.assertIn("README.md:1: shows Spring Kafka 4.1, but the BOM of Spring Boot 4.2.1 uses "
                      "4.2.1", output)
        self.assertIn("README.md:2: shows Spring WS 5.1, but demo-hello-world/ uses no version: "
                      "write '* Spring WS 5.1 (managed by Spring Boot)'", output)
        self.assertIn("README.md:3: Spring AI is managed by Spring Boot, but not in "
                      "BOOT_BOM_PROPERTIES", output)

    def test_graphql_schemas_queries_and_versions_are_checked(self):
        code, output = run("""\
            * Spring for GraphQL 2.1 (managed by Spring Boot)
            * GraphQL Java 26.2 (managed by Spring Boot)

            ```graphql
            type Query {
              greeting(id: ID!): String
            }
            ```

            ```graphql
            query greeting($id: ID!) {
              greeting(id: $id)
            }
            ```
            """)
        self.assertEqual(0, code, output)

        code, output = run("""\
            * Spring for GraphQL 2.0 (managed by Spring Boot)

            ```graphql
            type Mutation {
            ```
            """)
        self.assertEqual(1, code)
        self.assertIn("README.md:1: shows Spring for GraphQL 2.0, but the BOM of Spring Boot 4.2.1 "
                      "uses 2.1.1", output)
        self.assertIn("README.md:3: graphql block starting with 'type Mutation {' does not match",
                      output)

    def test_a_local_user_name_fails_and_is_not_printed(self):
        code, output = run(r"""
            ```text
            Starting Demo with PID 5 (D:\repos\demo started by Jane Doe in D:\repos\demo)
            JAVA_HOME : C:\Users\jane\jdk-25
            Starting DemoTests with PID 5 (started by jane in D:\repos\demo)
            ```
            """)
        self.assertEqual(1, code)
        self.assertIn("README.md:3: shows a local user name, replace it by CodeNotFound", output)
        self.assertIn("README.md:4: shows a local user name, replace it by CodeNotFound", output)
        self.assertIn("README.md:5: shows a local user name, replace it by CodeNotFound", output)
        self.assertNotIn("jane", output.lower())

    def test_the_masked_user_name_passes(self):
        code, output = run(r"""
            A server started by Maven in the build.

            ```text
            Starting Demo with PID 5 (D:\repos\demo started by CodeNotFound in D:\repos\demo)
            JAVA_HOME : C:\Users\CodeNotFound\jdk-25
            ```
            """)
        self.assertEqual(0, code, output)


if __name__ == "__main__":
    unittest.main()
