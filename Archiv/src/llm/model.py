from langchain_core.prompts import PromptTemplate
from langchain.chains import RetrievalQA
from langchain.retrievers import MultiQueryRetriever
import subprocess
from langchain.llms.base import LLM
from typing import Optional, List

class OllamaLLM(LLM):
    model: str = "llama2"

    def _call(self, prompt: str, stop: Optional[List[str]] = None) -> str:
        """
        Call the Ollama model to generate a response.
        """
        try:
            response = ollama_generate(prompt, model=self.model)
            if response is None or not isinstance(response, str):
                raise ValueError("Invalid response from ollama_generate")
            return response
        except Exception as e:
            print(f"Error generating response: {e}")
            return ""

    @property
    def _identifying_params(self) -> dict:
        """
        Return parameters for identifying the model.
        """
        return {"model": self.model}

    @property
    def _llm_type(self) -> str:
        """
        Return the type of the LLM.
        """
        return "custom_llama2"

def ollama_generate(prompt, model="llama2"):
    """
    Generate text using the Ollama CLI with the specified model.
    """
    try:
        process = subprocess.Popen(
            ["ollama", "run", model],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        # Send the prompt to the model and get the output
        output, error = process.communicate(input=prompt)

        # Log errors
        if error:
            print(f"CLI Error: {error}")

        # Handle empty or invalid output
        if not output:
            print("CLI returned no output.")
            return None

        return output.strip()

    except FileNotFoundError:
        print("Error: Ollama CLI not found. Ensure it is installed and in your PATH.")
        return None
    except Exception as e:
        print(f"Unexpected error in ollama_generate: {e}")
        return None




def llm_query(vector_store):
    # Retrieve context from the vector store
    sub_queries = [
    # Algemeine Unternehmensinformationen
    "Was ist der Name der Gesellschaft ?",
    "Wo ist der Rechts- und Verwaltungssitz der Gesellschaft?",
    "Was ist der Gegenstand des Unternehmens?",
    "Was ist die Rechtsform der Gesellschaft (z. B. GmbH, AG)?",
    "Wie viel beträgt das Stammkapital der Gesellschaft?",
    "Wie viele Geschäftsanteile und mit welchen Nennbeträgen übernimmt jeder Gesellschafter als Einlage auf das Stammkapital (Stammeinlage)?",
    "Was ist die Dauer der Gesellschaft, falls sie nicht auf unbestimmte Zeit festgelegt wird?",
    "Welcher Zeitraum wird als Geschäftsjahr festgelegt, falls es vom Kalenderjahr abweicht?",
    

    # Vertretung der Gesellschaft
    "Dürfen Geschäftsführer die Gesellschaft einzeln oder nur gemeinsam vertreten und welche Geschäfte bedürfen der Zustimmung durch die Gesellschafter?",
    "Wie wird die Gesellschaft vertreten, wenn nur ein Geschäftsführer bestellt ist?",
    "Wie erfolgt die Vertretung der Gesellschaft, wenn mehrere Geschäftsführer bestellt sind?",
    "Kann die Gesellschafterversammlung einem Geschäftsführer Einzelvertretungsbefugnis erteilen, und unter welchen Bedingungen?",
    "Ist es möglich, einzelne Geschäftsführer von den Beschränkungen des § 181 BGB zu befreien, und wenn ja, in welchem Umfang?",
    "Unter welchen Voraussetzungen kann ein Geschäftsführer die Gesellschaft uneingeschränkt bei Rechtsgeschäften mit sich selbst oder als Vertreter eines Dritten vertreten?",

    # Zustimmungspflichtige Geschäfte
    "Welche Geschäfte benötigen die Zustimmung der Gesellschafterversammlung, da sie über den gewöhnlichen Geschäftsbetrieb hinausgehen?",
    "Gibt es einen festgelegten Katalog der zustimmungsbedürftigen Geschäfte, und wie kann dieser von der Gesellschafterversammlung geändert oder ergänzt werden?",
    "Welche speziellen Arten von Rechtsgeschäften, wie z. B. Darlehensaufnahmen oder Grundstücksgeschäfte, unterliegen der Zustimmungspflicht der Gesellschafter?",
    "Unter welchen Bedingungen können Geschäftsführer ohne vorherige Zustimmung der Gesellschafter handeln?",
    "Wie bindend ist ein durch die Gesellschafterversammlung beschlossener Katalog zustimmungsbedürftiger Geschäfte für die Geschäftsführer?",
    "Unter welchen Bedingungen dürfen Geschäftsführer unaufschiebbare Geschäfte ohne vorherige Einwilligung der Gesellschafter durchführen?",
    "Welche Anforderungen bestehen für die Berichterstattung an die Gesellschafter bei unaufschiebbaren Geschäften?",
    "Können die Gesellschafter bestimmte Arten von Geschäften im Voraus genehmigen, und wenn ja, unter welchen Voraussetzungen?"
    ]

    # Initialize the LLM
    llm = OllamaLLM(model="llama2")

    # Create the Retriever
    #retriever = vector_store.as_retriever()
    retriever = MultiQueryRetriever.from_llm(
    llm=llm,
    retriever=vector_store.as_retriever(search_kwargs={"k": 1}),
    )

    # 2. Retrieve contexts for each sub-query
    retrieved_docs = []
    for sub_query in sub_queries:
        retrieved_docs = retriever.invoke(sub_query)
        if retrieved_docs:
            context = "\n".join([doc.page_content for doc in retrieved_docs])
            retrieved_docs.append(context)
        else:
            retrieved_docs.append("Keine relevanten Informationen gefunden.")

    # Combine retrieved contexts into a single formatted context
    formatted_context = "\n\n".join(f"### {sub_queries[i]}\n{context}" for i, context in enumerate(retrieved_docs))
    
    # Review the formatted context given from the vector base
    print(f"Context retrieved from the vector base: {formatted_context}")
    

    # Initialize the PromptTemplate
    prompt_template = PromptTemplate(
    template="""
    Du bist ein Experte für Gesellschaftsverträge. Analysiere den folgenden Abschnitt und extrahiere präzise Informationen basierend auf der vorgegebenen Struktur. Formatiere die Antwort klar und vollständig.

    ### Struktur der Zusammenfassung:
    1. Allgemeine Unternehmensinformationen
       - Was ist der Name der Gesellschaft?:
       - Wo ist der Rechts- und Verwaltungssitz der Gesellschaft?:
       - Was ist der Gegenstand des Unternehmens?:
       - Was ist die Rechtsform der Gesellschaft (z. B. GmbH, AG)?:
       - Wie viele Geschäftsanteile und mit welchen Nennbeträgen übernimmt jeder Gesellschafter als Einlage auf das Stammkapital (Stammeinlage)?:
       - Was ist die Dauer der Gesellschaft, falls sie nicht auf unbestimmte Zeit festgelegt wird?:
       - Welcher Zeitraum wird als Geschäftsjahr festgelegt, falls es vom Kalenderjahr abweicht?:

    2. Vertretung der Gesellschaft
       - Dürfen Geschäftsführer die Gesellschaft einzeln oder nur gemeinsam vertreten und welche Geschäfte bedürfen der Zustimmung durch die Gesellschafter?:
       - Wie wird die Gesellschaft vertreten, wenn nur ein Geschäftsführer bestellt ist?:
       - Wie erfolgt die Vertretung der Gesellschaft, wenn mehrere Geschäftsführer bestellt sind?:
       - Kann die Gesellschafterversammlung einem Geschäftsführer Einzelvertretungsbefugnis erteilen, und unter welchen Bedingungen?:
       - Ist es möglich, einzelne Geschäftsführer von den Beschränkungen des § 181 BGB zu befreien, und wenn ja, in welchem Umfang?:
       - Unter welchen Voraussetzungen kann ein Geschäftsführer die Gesellschaft uneingeschränkt bei Rechtsgeschäften mit sich selbst oder als Vertreter eines Dritten vertreten?:

    3. Zustimmungspflichtige Geschäfte
       - Welche Geschäfte benötigen die Zustimmung der Gesellschafterversammlung, da sie über den gewöhnlichen Geschäftsbetrieb hinausgehen?:
       - Gibt es einen festgelegten Katalog der zustimmungsbedürftigen Geschäfte, und wie kann dieser von der Gesellschafterversammlung geändert oder ergänzt werden?:
       - Welche speziellen Arten von Rechtsgeschäften, wie z. B. Darlehensaufnahmen oder Grundstücksgeschäfte, unterliegen der Zustimmungspflicht der Gesellschafter?:
       - Unter welchen Bedingungen können Geschäftsführer ohne vorherige Zustimmung der Gesellschafter handeln?:
       - Wie bindend ist ein durch die Gesellschafterversammlung beschlossener Katalog zustimmungsbedürftiger Geschäfte für die Geschäftsführer?:
       - Unter welchen Bedingungen dürfen Geschäftsführer unaufschiebbare Geschäfte ohne vorherige Einwilligung der Gesellschafter durchführen?:
       - Welche Anforderungen bestehen für die Berichterstattung an die Gesellschafter bei unaufschiebbaren Geschäften?:
       -Können die Gesellschafter bestimmte Arten von Geschäften im Voraus genehmigen, und wenn ja, unter welchen Voraussetzungen?:
    Hier ist der Abschnitt des Berichts:
    {formatted_context}

    **Antwort:**
    """,
    input_variables=["context"]
    )

    # Create the RetrievalQA workflow
    qa_chain = RetrievalQA.from_chain_type(
        llm=llm,
        chain_type="stuff",
        retriever=retriever,
        return_source_documents=False
    )

    # Execute the query with the formatted prompt
    try:
        response = qa_chain.invoke(prompt_template)
    except Exception as e:
        print(f"Fehler bei der Anfrage: {e}")
        response = None

    return response




