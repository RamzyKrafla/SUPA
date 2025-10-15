# Pinecone vector database service
# Manages vector storage and retrieval for RAG system

from pinecone import Pinecone, ServerlessSpec
from typing import List, Dict, Any, Optional
from app.config import settings
import logging

# Set up logging
logger = logging.getLogger(__name__)

class PineconeService:
    """
    Service class for managing Pinecone vector database operations.
    Handles index creation, vector upserts, and similarity searches.
    """
    
    def __init__(self):
        """Initialize Pinecone client and connect to index"""
        # Initialize Pinecone client with API key
        self.pc = Pinecone(api_key=settings.pinecone_api_key)
        
        # Store index name from settings
        self.index_name = settings.pinecone_index_name
        
        # Connect to the index (will be created if doesn't exist)
        self.index = None
        self._ensure_index_exists()
    
    def _ensure_index_exists(self):
        """
        Create Pinecone index if it doesn't exist, otherwise connect to it.
        This method is called during initialization.
        """
        try:
            # Check if index already exists
            existing_indexes = self.pc.list_indexes()
            index_names = [idx.name for idx in existing_indexes]
            
            if self.index_name not in index_names:
                # Create new index with serverless configuration
                logger.info(f"Creating new Pinecone index: {self.index_name}")
                self.pc.create_index(
                    name=self.index_name,
                    dimension=settings.embedding_dimensions,  # Must match embedding model
                    metric="cosine",  # Cosine similarity for semantic search
                    spec=ServerlessSpec(
                        cloud="aws",  # Cloud provider
                        region=settings.pinecone_environment  # Region from settings
                    )
                )
                logger.info(f"Index {self.index_name} created successfully")
            else:
                logger.info(f"Index {self.index_name} already exists")
            
            # Connect to the index
            self.index = self.pc.Index(self.index_name)
            
        except Exception as e:
            logger.error(f"Error ensuring index exists: {e}")
            raise
    
    async def upsert_vectors(
        self,
        vectors: List[tuple],  # List of (id, embedding, metadata) tuples
        namespace: str
    ) -> Dict[str, Any]:
        """
        Insert or update vectors in Pinecone index.
        
        Args:
            vectors: List of tuples (id, embedding_vector, metadata_dict)
            namespace: Pinecone namespace (typically hotel_id)
            
        Returns:
            Upsert response from Pinecone
        """
        try:
            # Upsert vectors to specific namespace
            response = self.index.upsert(
                vectors=vectors,
                namespace=namespace
            )
            logger.info(f"Upserted {len(vectors)} vectors to namespace {namespace}")
            return response
        except Exception as e:
            logger.error(f"Error upserting vectors: {e}")
            raise
    
    async def query_vectors(
        self,
        query_embedding: List[float],  # Embedding vector of the query
        namespace: str,
        top_k: int = None,  # Number of results to return
        filter_metadata: Optional[Dict[str, Any]] = None  # Optional metadata filter
    ) -> List[Dict[str, Any]]:
        """
        Search for similar vectors in Pinecone.
        
        Args:
            query_embedding: Embedding vector of the user query
            namespace: Pinecone namespace to search in
            top_k: Number of top results to return (defaults to settings.top_k_results)
            filter_metadata: Optional metadata filter for results
            
        Returns:
            List of matched results with scores and metadata
        """
        try:
            # Use default top_k from settings if not provided
            if top_k is None:
                top_k = settings.top_k_results
            
            # Query the index for similar vectors
            results = self.index.query(
                vector=query_embedding,
                namespace=namespace,
                top_k=top_k,
                include_metadata=True,  # Include metadata in results
                filter=filter_metadata  # Apply metadata filter if provided
            )
            
            # Extract matches from results
            matches = []
            for match in results.matches:
                matches.append({
                    "id": match.id,  # Vector ID
                    "score": match.score,  # Similarity score
                    "metadata": match.metadata  # Document metadata
                })
            
            logger.info(f"Found {len(matches)} matches in namespace {namespace}")
            return matches
            
        except Exception as e:
            logger.error(f"Error querying vectors: {e}")
            raise
    
    async def delete_vectors(
        self,
        ids: List[str],
        namespace: str
    ) -> Dict[str, Any]:
        """
        Delete specific vectors from the index.
        
        Args:
            ids: List of vector IDs to delete
            namespace: Pinecone namespace
            
        Returns:
            Delete response from Pinecone
        """
        try:
            # Delete vectors by ID
            response = self.index.delete(
                ids=ids,
                namespace=namespace
            )
            logger.info(f"Deleted {len(ids)} vectors from namespace {namespace}")
            return response
        except Exception as e:
            logger.error(f"Error deleting vectors: {e}")
            raise
    
    async def delete_namespace(self, namespace: str) -> Dict[str, Any]:
        """
        Delete all vectors in a namespace.
        
        Args:
            namespace: Pinecone namespace to delete
            
        Returns:
            Delete response from Pinecone
        """
        try:
            # Delete entire namespace
            response = self.index.delete(
                delete_all=True,
                namespace=namespace
            )
            logger.info(f"Deleted namespace {namespace}")
            return response
        except Exception as e:
            logger.error(f"Error deleting namespace: {e}")
            raise
    
    async def get_index_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the index.
        
        Returns:
            Dictionary with index statistics
        """
        try:
            # Fetch index statistics
            stats = self.index.describe_index_stats()
            return stats
        except Exception as e:
            logger.error(f"Error getting index stats: {e}")
            raise

# Create a global instance to be imported throughout the app
pinecone_service = PineconeService()

